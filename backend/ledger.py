"""Append-only SHA-256 hash chain (QLDB-inspired). Tamper-evident, not tamper-proof."""
import hashlib
import json

from backend import clock, db

GENESIS = "0" * 64


def canonical(payload: dict) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def block_hash(prev_hash: str, seq: int, ts: str, event_type: str, payload: dict) -> str:
    return hashlib.sha256(f"{prev_hash}|{seq}|{ts}|{event_type}|{canonical(payload)}".encode()).hexdigest()


def append(event_type: str, payload: dict, session_id: str | None) -> dict:
    """Atomically append one block and return it."""
    with db.LOCK:
        conn = db.get()
        last = conn.execute("SELECT seq, hash FROM ledger ORDER BY seq DESC LIMIT 1").fetchone()
        seq = (last["seq"] + 1) if last else 1
        prev = last["hash"] if last else GENESIS
        ts = clock.now()
        h = block_hash(prev, seq, ts, event_type, payload)
        conn.execute(
            "INSERT INTO ledger (seq, session_id, ts, event_type, payload_json, prev_hash, hash) VALUES (?,?,?,?,?,?,?)",
            (seq, session_id, ts, event_type, canonical(payload), prev, h),
        )
        conn.commit()
    return {"seq": seq, "session_id": session_id, "ts": ts, "event_type": event_type,
            "payload": payload, "prev_hash": prev, "hash": h}


def blocks(session_id: str | None = None) -> list[dict]:
    sql = "SELECT * FROM ledger" + (" WHERE session_id=?" if session_id else "") + " ORDER BY seq"
    rows = db.query(sql, (session_id,) if session_id else ())
    return [{**r, "payload": json.loads(r.pop("payload_json"))} for r in rows]


def verify_blocks(chain: list[dict], anchor: dict | None = None) -> dict:
    """Recompute every hash in seq order; optionally compare against an external anchor."""
    prev, broken = GENESIS, None
    for b in chain:
        expected = block_hash(prev, b["seq"], b["ts"], b["event_type"], b["payload"])
        if b["prev_hash"] != prev or b["hash"] != expected:
            broken = b["seq"]
            break
        prev = b["hash"]
    anchor_ok = None
    if anchor:
        stored = next((b["hash"] for b in chain if b["seq"] == anchor["seq"]), None)
        anchor_ok = stored == anchor["hash"]
    head = chain[-1] if chain else None
    return {"ok": broken is None and anchor_ok is not False, "broken_seq": broken, "anchor_ok": anchor_ok,
            "length": len(chain), "head": head["hash"] if head else GENESIS,
            "head_seq": head["seq"] if head else 0}


def verify_chain(anchor: dict | None = None) -> dict:
    return verify_blocks(blocks(), anchor)


def head(session_id: str | None = None) -> dict:
    sql = "SELECT seq, hash FROM ledger" + (" WHERE session_id=?" if session_id else "") + " ORDER BY seq DESC LIMIT 1"
    rows = db.query(sql, (session_id,) if session_id else ())
    return rows[0] if rows else {"seq": 0, "hash": GENESIS}
