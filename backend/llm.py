"""One OpenAI-compatible client: local (Ollama), cloud (Groq), replay (recorded JSON)."""
import hashlib
import json
import logging
import os
import tempfile
import threading
import time
from collections import deque

from pydantic import BaseModel, ValidationError

from backend import blackboard, events
from backend.config import settings

log = logging.getLogger(__name__)
_cache_lock = threading.Lock()
_window: deque = deque()  # (timestamp, tokens) for the cloud TPM throttle
_throttle_lock = threading.Lock()


class ReplayMiss(Exception):
    """No recorded response for this prompt."""


class LLMOutputError(Exception):
    """Model output failed schema validation twice."""


def cache_key(ks: str, prompt: str) -> str:
    return hashlib.sha256(f"{ks}|{prompt}".encode()).hexdigest()


def load_cache() -> dict:
    path = settings().replay_cache
    if not path.exists():
        return {"entries": {}}
    return json.loads(path.read_text(encoding="utf-8"))


def _save(key: str, record: dict) -> None:
    """Atomic write of one recorded response."""
    path = settings().replay_cache
    with _cache_lock:
        data = load_cache()
        data["entries"][key] = record
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1, sort_keys=True)
        os.replace(tmp, path)


def provider_for(mode: str) -> tuple[str, str]:
    s = settings()
    return {"cloud": ("groq", s.groq_model), "local": ("ollama", s.llm_model)}.get(mode, ("replay", "recorded"))


def _client(mode: str):
    s = settings()
    if mode == "cloud" and not s.groq_api_key:
        raise LLMOutputError("GROQ_API_KEY is not set")
    from openai import OpenAI
    if mode == "cloud":
        if not s.groq_api_key:
            raise LLMOutputError("GROQ_API_KEY is not set")
        return OpenAI(base_url=s.groq_base_url, api_key=s.groq_api_key, max_retries=2, timeout=90), s.groq_model
    return OpenAI(base_url=s.llm_base_url, api_key=s.llm_api_key, max_retries=1, timeout=300), s.llm_model


def _throttle(estimate: int) -> None:
    """Keep cloud usage under GROQ_TPM tokens per rolling minute."""
    tpm = settings().groq_tpm
    with _throttle_lock:
        while True:
            now = time.monotonic()
            while _window and now - _window[0][0] > 60:
                _window.popleft()
            if not _window or sum(t for _, t in _window) + estimate <= tpm:
                return
            time.sleep(max(0.5, 60 - (now - _window[0][0])))


def _call(mode: str, messages: list[dict]) -> tuple[str, int, str]:
    client, model = _client(mode)
    kwargs = {"model": model, "messages": messages, "temperature": 0.2, "response_format": {"type": "json_object"}}
    if mode == "cloud":
        _throttle(sum(len(m["content"]) for m in messages) // 4 + 1200)
        kwargs["reasoning_effort"] = "low"
    r = client.chat.completions.create(**kwargs)
    tokens = r.usage.total_tokens if r.usage else 0
    if mode == "cloud":
        with _throttle_lock:
            _window.append((time.monotonic(), tokens))
    return r.choices[0].message.content or "", tokens, model


def complete(ks: str, system: str, prompt: str, schema: type[BaseModel], mode: str,
             session_id: str | None = None) -> BaseModel:
    """Return schema-validated output; one retry with the validation error appended."""
    key = cache_key(ks, prompt)
    if mode == "replay":
        rec = load_cache()["entries"].get(key)
        if rec is None:
            raise ReplayMiss(f"no recorded response for {ks} ({key[:10]})")
        _count(session_id, "replay", rec.get("model", "recorded"), rec.get("tokens", 0))
        return schema.model_validate_json(rec["content"])

    messages = [{"role": "system", "content": system}, {"role": "user", "content": prompt}]
    total = 0
    for attempt in range(2):
        content, tokens, model = _call(mode, messages)
        total += tokens
        _count(session_id, provider_for(mode)[0], model, tokens)
        try:
            out = schema.model_validate_json(content)
        except ValidationError as err:
            log.warning("%s output invalid (attempt %d): %s", ks, attempt + 1, err.errors()[:2])
            messages += [{"role": "assistant", "content": content},
                         {"role": "user", "content": f"Your previous output failed validation: {err}. "
                                                     "Return corrected JSON only."}]
            continue
        if settings().record:
            _save(key, {"ks": ks, "content": content, "tokens": total, "model": model,
                        "provider": provider_for(mode)[0]})
        return out
    raise LLMOutputError(f"{ks} returned invalid JSON twice")


def _count(session_id: str | None, provider: str, model: str, tokens: int) -> None:
    if session_id:
        blackboard.add_usage(session_id, 1, tokens)
    events.emit({"type": "llm.call", "session_id": session_id, "provider": provider, "model": model,
                 "tokens": tokens})
