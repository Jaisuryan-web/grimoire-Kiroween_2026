import pytest
from fastapi.testclient import TestClient

from backend.app import app


@pytest.fixture
def client(fake_llm):
    with TestClient(app) as c:
        yield c


def test_health(client):
    assert client.get("/health").json() == {"ok": True}


def test_session_lifecycle(client, monkeypatch):
    r = client.post("/sessions", json={"spec": "auth"})
    assert r.status_code == 201
    sid = r.json()["id"]
    l0 = client.get(f"/sessions/{sid}/entries", params={"level": 0}).json()
    assert len(l0) == 4 and all(e["level"] == 0 for e in l0)
    # replay mode with an empty cache: KSIs are rejected with ReplayMiss, session still finishes
    assert client.post(f"/sessions/{sid}/run", json={"max_ksis": 5}).status_code == 202
    assert client.post(f"/sessions/{sid}/run", json={}).status_code == 409
    agenda = client.get(f"/sessions/{sid}/agenda").json()
    assert any("no recorded response" in (i["reason"] or "") for i in agenda)
    m = client.get(f"/sessions/{sid}/metrics").json()
    assert m["requirements_total"] == 4
    assert "grimoire-ledger-anchor" in client.get(f"/sessions/{sid}/plan").json()["markdown"]


def test_ledger_and_verify(client):
    client.post("/sessions", json={"spec": "upload"})
    blocks = client.get("/ledger").json()
    assert blocks and blocks[0]["prev_hash"] == "0" * 64
    head = blocks[-1]
    assert client.get("/ledger/verify").json()["ok"]
    good = client.get("/ledger/verify", params={"anchor_seq": head["seq"], "anchor_hash": head["hash"]}).json()
    assert good["anchor_ok"] is True
    bad = client.get("/ledger/verify", params={"anchor_seq": head["seq"], "anchor_hash": "f" * 64}).json()
    assert bad["anchor_ok"] is False and not bad["ok"]


def test_tamper_is_in_memory_only(client):
    client.post("/sessions", json={"spec": "upload"})
    r = client.post("/demo/tamper", json={"seq": 2}).json()
    assert r["broken_seq"] == 2 and not r["ok"]
    forged = client.post("/demo/tamper", json={"seq": 2, "forge": True}).json()
    assert forged["broken_seq"] is None and forged["anchor_ok"] is False
    assert client.get("/ledger/verify").json()["ok"]


def test_validation_and_404(client):
    assert client.post("/sessions", json={"spec": "nope"}).status_code == 422
    assert client.get("/sessions/missing/entries").status_code == 404


def test_live_refused_when_disabled(client):
    r = client.post("/sessions", json={"spec": "auth", "mode": "live"})
    assert r.status_code == 429 and "LIVE_ENABLED" in r.json()["detail"]
    assert client.get("/live/status").json()["enabled"] is False
