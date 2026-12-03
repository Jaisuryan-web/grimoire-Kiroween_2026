"""Shared fixtures: temp DB, temp replay cache, fixed clock, fake LLM transport."""
import json

import pytest

from backend import clock, db, live, llm


@pytest.fixture(autouse=True)
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "t.db"))
    monkeypatch.setenv("REPLAY_CACHE", str(tmp_path / "cache.json"))
    monkeypatch.setenv("DEMO_FIXED_CLOCK", "1")
    monkeypatch.setenv("DEMO_SEED", "0")
    monkeypatch.setenv("DEMO_FIXTURES", "1")
    monkeypatch.setenv("REPLAY_STEP_DELAY", "0")
    monkeypatch.setenv("RECORD", "0")
    monkeypatch.setenv("LIVE_ENABLED", "0")
    db.init_schema(str(tmp_path / "t.db"), fresh=True)
    clock.reset()
    live.reset()
    yield tmp_path


def fake_reply(messages: list[dict]) -> str:
    """Deterministic stand-in for a model: good, approved proposals."""
    system, user = messages[0]["content"], json.loads(messages[1]["content"])
    if system.startswith("You are the Architect"):
        text = user["requirement"]["text"].lower()
        comp = "auth" if "password" in text or "log" in text else "api"
        return json.dumps({"hypotheses": [{"target": "x", "title": f"Design for {user['requirement']['id']}",
                                           "component": comp, "api": "POST /x", "data_model": "id",
                                           "rationale": "r", "confidence": 0.7}]})
    if system.startswith("You are the Developer"):
        return json.dumps({"hypotheses": [{"target": "x", "title": "Argon2 on PostgreSQL",
                                           "component": user["design"]["component"],
                                           "approach": "hash with argon2, store in postgres, limit with slowapi",
                                           "libraries": ["argon2-cffi", "psycopg2-binary", "slowapi"],
                                           "database": "postgresql", "password_storage": "argon2",
                                           "secrets_in_code": False, "rate_limited": True,
                                           "test_criteria": ["hash verified on login"], "confidence": 0.8}]})
    return json.dumps({"objections": []})


@pytest.fixture
def fake_llm(monkeypatch):
    calls = []

    def _call(mode, messages):
        calls.append(messages)
        return fake_reply(messages), 100, "fake-model"

    monkeypatch.setattr(llm, "_call", _call)
    return calls
