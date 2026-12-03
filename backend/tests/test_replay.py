"""LLM client (replay hit/miss, record, retry, invalid) and replay determinism."""
import json

import pytest

from backend import cli, llm, service
from backend.models import CriticOut


def test_replay_miss():
    with pytest.raises(llm.ReplayMiss):
        llm.complete("Critic", "sys", "p", CriticOut, "replay")


def test_record_then_replay_hit(fake_llm, monkeypatch):
    monkeypatch.setenv("RECORD", "1")
    msgs = '{"x": 1}'
    monkeypatch.setattr(llm, "_call", lambda mode, m: ('{"objections": []}', 42, "m1"))
    llm.complete("Critic", "You are the Critic", msgs, CriticOut, "local")
    cache = llm.load_cache()["entries"]
    assert cache[llm.cache_key("Critic", msgs)]["tokens"] == 42
    monkeypatch.setenv("RECORD", "0")
    assert llm.complete("Critic", "sys", msgs, CriticOut, "replay").objections == []


def test_retry_once_then_success(monkeypatch):
    replies = iter(['{"objections": [{"reason": 1}]}', '{"objections": []}'])
    seen = []
    monkeypatch.setattr(llm, "_call", lambda mode, m: (seen.append(list(m)) or next(replies), 10, "m"))
    assert llm.complete("Critic", "s", "p", CriticOut, "local").objections == []
    assert "failed validation" in seen[1][-1]["content"]


def test_invalid_twice_raises(monkeypatch):
    monkeypatch.setattr(llm, "_call", lambda mode, m: ("not json", 10, "m"))
    with pytest.raises(llm.LLMOutputError):
        llm.complete("Critic", "s", "p", CriticOut, "local")


def test_cloud_without_key_fails(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "")
    with pytest.raises(llm.LLMOutputError):
        llm.complete("Critic", "s", "p", CriticOut, "cloud")


def test_replay_deterministic_from_recorded_cache(fake_llm, monkeypatch):
    """Record once with the fake model, then two replays on fresh DBs give identical heads."""
    monkeypatch.setenv("RECORD", "1")
    monkeypatch.setenv("LLM_MODE", "local")
    from backend import clock, db, scheduler
    for spec in ("auth", "upload"):
        db.init_schema(fresh=True)
        clock.reset()
        scheduler.run_session(service.create_session(spec, "local")["id"], 40, delay=0)
    monkeypatch.setenv("RECORD", "0")
    monkeypatch.setattr(llm, "_call", lambda *a: pytest.fail("replay must not call the model"))
    # seed order (auth then upload in one DB) differs from recording (separate DBs) on purpose:
    # replay keys are session-independent, so this must still hit the cache.
    a, b = cli.seed_heads(), cli.seed_heads()
    assert a == b
    assert a["auth"]["seq"] > 0
    misses = db.query("SELECT COUNT(*) AS n FROM agenda WHERE reason LIKE 'no recorded%'")[0]["n"]
    assert misses == 0


def test_hosted_heads_match_committed_anchors(monkeypatch):
    """Only meaningful once demo/replay_cache.json and demo/anchors.json are committed."""
    from backend.config import ROOT
    cache, anchors = ROOT / "demo" / "replay_cache.json", ROOT / "demo" / "anchors.json"
    if not (cache.exists() and anchors.exists()):
        pytest.skip("no recorded cache/anchors yet")
    monkeypatch.setenv("REPLAY_CACHE", str(cache))
    assert cli.seed_heads() == json.loads(anchors.read_text(encoding="utf-8"))
