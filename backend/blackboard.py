"""Blackboard: sessions and entries. Every write is ledgered BEFORE its event is emitted."""
import json
import uuid

from backend import clock, db, events, ledger

_JSON_FIELDS = ("supports", "contradicts", "rule_ids")


def _row(r: dict) -> dict:
    e = dict(r)
    e["content"] = json.loads(e.pop("content_json"))
    for f in _JSON_FIELDS:
        e[f] = json.loads(e[f] or "[]")
    e["is_fixture"] = bool(e["is_fixture"])
    return e


def local_id(entry_id: str) -> str:
    """Session-independent id shown to LLMs (keeps replay keys stable)."""
    return entry_id.split(":")[-1]


def create_session(spec_name: str, mode: str, pipeline: str = "grimoire",
                   provider: str = "", model: str = "") -> dict:
    from backend.config import settings
    with db.LOCK:
        if settings().demo_fixed_clock:
            n = db.query("SELECT COUNT(*) AS n FROM sessions")[0]["n"] + 1
            sid = f"{spec_name}-{n}"
        else:
            sid = f"{spec_name}-{uuid.uuid4().hex[:6]}"
        s = {"id": sid, "spec_name": spec_name, "mode": mode, "pipeline": pipeline, "status": "created",
             "created_at": clock.now(), "provider": provider, "model": model}
        db.execute("INSERT INTO sessions (id, spec_name, mode, pipeline, status, created_at, provider, model) "
                   "VALUES (?,?,?,?,?,?,?,?)", tuple(s.values()))
    blk = ledger.append("session.created", s, sid)
    events.emit({"type": "session.created", "session_id": sid, "session": s, "ledger_seq": blk["seq"]})
    return s


def get_session(session_id: str) -> dict | None:
    rows = db.query("SELECT * FROM sessions WHERE id=?", (session_id,))
    return rows[0] if rows else None


def list_sessions() -> list[dict]:
    return db.query("SELECT * FROM sessions ORDER BY rowid DESC")


def set_session(session_id: str, **fields) -> None:
    cols = ", ".join(f"{k}=?" for k in fields)
    db.execute(f"UPDATE sessions SET {cols} WHERE id=?", (*fields.values(), session_id))


def add_usage(session_id: str, calls: int, tokens: int) -> None:
    db.execute("UPDATE sessions SET llm_calls=llm_calls+?, tokens=tokens+? WHERE id=?", (calls, tokens, session_id))


def add_entry(session_id: str, level: int, kind: str, title: str, content: dict, author_ks: str,
              target_id: str | None = None, supports: list | None = None, contradicts: list | None = None,
              confidence: float = 0.5, status: str = "open", rule_ids: list | None = None,
              is_fixture: bool = False) -> dict:
    """Insert an entry, seal it in the ledger, then emit entry.created."""
    with db.LOCK:
        n = db.query("SELECT COUNT(*) AS n FROM entries WHERE session_id=?", (session_id,))[0]["n"] + 1
        e = {"id": f"{session_id}:E{n}", "session_id": session_id, "level": level, "kind": kind,
             "target_id": target_id, "title": title[:120], "content": content, "author_ks": author_ks,
             "supports": supports or [], "contradicts": contradicts or [], "confidence": float(confidence),
             "status": status, "rule_ids": rule_ids or [], "is_fixture": bool(is_fixture), "created_at": clock.now()}
        db.execute(
            "INSERT INTO entries (id, session_id, level, kind, target_id, title, content_json, author_ks, supports,"
            " contradicts, confidence, status, rule_ids, is_fixture, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (e["id"], session_id, level, kind, target_id, e["title"], json.dumps(content), author_ks,
             json.dumps(e["supports"]), json.dumps(e["contradicts"]), e["confidence"], status,
             json.dumps(e["rule_ids"]), int(is_fixture), e["created_at"]))
        blk = ledger.append("entry.created", e, session_id)
    events.emit({"type": "entry.created", "session_id": session_id, "entry": e, "ledger_seq": blk["seq"]})
    return e


def update_entry(entry_id: str, **fields) -> dict:
    """Update status / rule_ids / contradicts, seal the change, then emit entry.updated."""
    allowed = {"status", "rule_ids", "contradicts"}
    if not fields or set(fields) - allowed:
        raise ValueError(f"only {allowed} can be updated")
    with db.LOCK:
        vals = [json.dumps(v) if k in _JSON_FIELDS else v for k, v in fields.items()]
        db.execute(f"UPDATE entries SET {', '.join(f'{k}=?' for k in fields)} WHERE id=?", (*vals, entry_id))
        e = get_entry(entry_id)
        blk = ledger.append("entry.updated", {"id": entry_id, **fields}, e["session_id"])
    events.emit({"type": "entry.updated", "session_id": e["session_id"], "entry": e, "ledger_seq": blk["seq"]})
    return e


def get_entry(entry_id: str) -> dict | None:
    rows = db.query("SELECT * FROM entries WHERE id=?", (entry_id,))
    return _row(rows[0]) if rows else None


def get_entries(session_id: str, level: int | None = None, status: str | None = None,
                kind: str | None = None, target_id: str | None = None) -> list[dict]:
    sql, args = "SELECT * FROM entries WHERE session_id=?", [session_id]
    for col, val in (("level", level), ("status", status), ("kind", kind), ("target_id", target_id)):
        if val is not None:
            sql += f" AND {col}=?"
            args.append(val)
    return [_row(r) for r in db.query(sql + " ORDER BY rowid", tuple(args))]


def update_requirement_state(req_id: str, new_state: str, increment_recovery: bool = False) -> dict:
    """Commit requirement state and its ledger block together under the shared lock."""
    transitions = {"Pending": {"In Progress"}, "In Progress": {"Recovering", "Covered", "Unresolved"},
                   "Recovering": {"In Progress", "Covered", "Unresolved"}, "Covered": set(), "Unresolved": set()}
    with db.LOCK:
        req = get_entry(req_id)
        if not req or req["level"] != 0:
            raise ValueError(f"not an L0 requirement: {req_id}")
        content = dict(req["content"])
        old = content.get("state", "Pending")
        count = content.get("recovery_attempt", 0)
        if new_state not in transitions[old]:
            raise ValueError(f"invalid transition: {old} -> {new_state}")
        if increment_recovery and new_state != "Recovering":
            raise ValueError("increment_recovery only valid for Recovering")
        if new_state == "Recovering":
            if not increment_recovery:
                raise ValueError("Recovering requires increment")
            if count >= 2:
                raise ValueError("recovery_attempt already at max (2)")
            count += 1
            content["recovery_timestamp"] = clock.now()
        if new_state == "Unresolved" and count != 2:
            raise ValueError("Unresolved requires two recovery attempts")
        content.update(state=new_state, recovery_attempt=count)
        payload = dict(requirement_id=req_id, old_state=old, new_state=new_state, recovery_attempt=count)
        conn = db.get()
        try:
            conn.execute("UPDATE entries SET content_json=? WHERE id=?", (json.dumps(content), req_id))
            last = conn.execute("SELECT seq, hash FROM ledger ORDER BY seq DESC LIMIT 1").fetchone()
            seq, prev = (last["seq"]+1, last["hash"]) if last else (1, ledger.GENESIS)
            ts = clock.now()
            h = ledger.block_hash(prev, seq, ts, "requirement.state_changed", payload)
            conn.execute("INSERT INTO ledger VALUES (?,?,?,?,?,?,?)", (seq, req["session_id"], ts,
                         "requirement.state_changed", ledger.canonical(payload), prev, h))
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        req = get_entry(req_id)
    events.emit(dict(type="requirement."+new_state.lower().replace(" ", "_"), session_id=req["session_id"],
                     entry=req, ledger_seq=seq, **payload))
    return req


def get_requirement_state(req_id: str) -> dict:
    """
    Get requirement state summary with backward compatibility for legacy requirements.
    
    Returns:
        {
            "state": "Pending" | "In Progress" | "Recovering" | "Covered" | "Unresolved",
            "recovery_attempt": int,
            "recovery_timestamp": str | None
        }
    """
    req = get_entry(req_id)
    if not req:
        return {"state": "Unknown", "recovery_attempt": 0, "recovery_timestamp": None}
    
    return {
        "state": req["content"].get("state", "Pending"),
        "recovery_attempt": req["content"].get("recovery_attempt", 0),
        "recovery_timestamp": req["content"].get("recovery_timestamp")
    }
