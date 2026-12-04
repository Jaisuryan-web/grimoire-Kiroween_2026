"""Focus-of-control scheduler (Hearsay-II): preconditions -> KSIs on an agenda -> run highest priority."""
import logging
import time
from collections import deque

from backend import blackboard, clock, db, events, ledger, llm, metrics
from backend.config import settings
from backend.ks.architect import Architect
from backend.ks.base import KnowledgeSource
from backend.ks.critic import Critic
from backend.ks.developer import Developer
from backend.ks.legacy import LegacyAgent
from backend.ks.verifier import Verifier, finalize

log = logging.getLogger(__name__)
LEVEL_WEIGHT = {0: 1.0, 1: 1.1, 2: 1.2, 3: 0.5}
COOLDOWN = 3
LLM_MODES = {"replay": "replay", "live": "cloud", "local": "local", "cloud": "cloud"}
_running: set[str] = set()


def registry(spec_name: str, fixtures: bool | None = None) -> list[KnowledgeSource]:
    ks: list[KnowledgeSource] = [Architect(), Developer(), Critic(), Verifier()]
    if (settings().demo_fixtures if fixtures is None else fixtures) and spec_name == "auth":
        ks.append(LegacyAgent())
    return ks


def priority(ks: KnowledgeSource, e: dict, now: str) -> float:
    staleness = min(1.0, max(0.0, clock.minutes_between(e["created_at"], now)) / 10)
    return round(ks.rate(e) * LEVEL_WEIGHT[e["level"]] * (1 - staleness), 4)


def agenda(session_id: str) -> list[dict]:
    return db.query("SELECT * FROM agenda WHERE session_id=? ORDER BY rowid", (session_id,))


def _set_state(item: dict, state: str, reason: str | None = None) -> None:
    item.update(state=state, reason=reason)
    db.execute("UPDATE agenda SET state=?, reason=? WHERE id=?", (state, reason, item["id"]))


def _emit_agenda(session_id: str) -> None:
    items = agenda(session_id)
    shown = [i for i in items if i["state"] in ("queued", "running")] + \
            [i for i in items if i["state"] in ("done", "rejected")][-8:]
    events.emit({"type": "agenda.updated", "session_id": session_id, "agenda": shown})


def _pick(queued: list[dict], history: list[tuple[str, str]]) -> dict:
    """Highest priority; tie-break created_at then KS name. Cooldown only reorders, never blocks forever."""
    order = sorted(queued, key=lambda i: (-i["priority"], i["created_at"], i["ks"]))
    recent = set(history[-COOLDOWN:])
    return next((i for i in order if (i["ks"], i["trigger_entry"]) not in recent), order[0])


def run_session(session_id: str, max_ksis: int | None = None, ks_list: list[KnowledgeSource] | None = None,
                fixtures: bool | None = None, delay: float | None = None) -> dict:
    """Run the agenda until empty, max_ksis reached or token budget hit. Deterministic for the same inputs."""
    sess = blackboard.get_session(session_id)
    if sess is None:
        raise KeyError(session_id)
    if session_id in _running:
        raise RuntimeError("session already running")
    _running.add(session_id)
    s = settings()
    max_ksis = max_ksis or s.max_ksis
    session = {**sess, "llm_mode": LLM_MODES.get(sess["mode"], "replay")}
    ks_by_name = {k.name: k for k in (ks_list or registry(sess["spec_name"], fixtures))}
    pending = deque(blackboard.get_entries(session_id))
    seen = {(i["ks"], i["trigger_entry"]) for i in agenda(session_id)}
    recovery_seen = set()
    history: list[tuple[str, str]] = []

    def listener(evt: dict) -> None:
        if evt.get("session_id") == session_id and (evt["type"] in ("entry.created", "entry.updated") or evt["type"] == "requirement.recovering"):
            pending.append(evt["entry"])

    events.subscribe(listener)
    blackboard.set_session(session_id, status="running")
    if delay is None:
        delay = s.replay_step_delay if sess["mode"] == "replay" else 0
    try:
        while True:
            while pending:
                e = blackboard.get_entry(pending.popleft()["id"])
                for ks in ks_by_name.values():
                    recovery_key = (e["id"], e["content"].get("recovery_attempt"))
                    recovering = session["llm_mode"] != "replay" and not settings().record and ks.name == "Architect" and e["level"] == 0 and e["content"].get("state") == "Recovering"
                    if ((recovering and recovery_key not in recovery_seen) or (not recovering and (ks.name, e["id"]) not in seen)) and ks.precondition(e):
                        if recovering:
                            recovery_seen.add(recovery_key)
                        seen.add((ks.name, e["id"]))
                        n = len(agenda(session_id)) + 1
                        db.execute("INSERT INTO agenda (id, session_id, ks, trigger_entry, priority, state, created_at)"
                                   " VALUES (?,?,?,?,?,?,?)", (f"{session_id}:K{n}", session_id, ks.name, e["id"],
                                                               priority(ks, e, clock.now()), "queued", e["created_at"]))
            _emit_agenda(session_id)
            queued = [i for i in agenda(session_id) if i["state"] == "queued"]
            used = blackboard.get_session(session_id)["tokens"]
            if not queued or len(history) >= max_ksis or used >= s.token_budget:
                break
            item = _pick(queued, history)
            ks, trigger = ks_by_name[item["ks"]], blackboard.get_entry(item["trigger_entry"])
            if not ks.precondition(trigger):
                _set_state(item, "rejected", "precondition no longer holds")
                events.emit({"type": "ksi.rejected", "session_id": session_id, "ksi": item})
                continue
            _set_state(item, "running")
            events.emit({"type": "ksi.started", "session_id": session_id, "ksi": item})
            _emit_agenda(session_id)
            if delay:
                time.sleep(delay)
            history.append((ks.name, trigger["id"]))
            try:
                ks.action(session, trigger)
                _set_state(item, "done")
                events.emit({"type": "ksi.finished", "session_id": session_id, "ksi": item})
            except (llm.ReplayMiss, llm.LLMOutputError) as err:
                _set_state(item, "rejected", str(err)[:200])
                events.emit({"type": "ksi.rejected", "session_id": session_id, "ksi": item})
            except Exception as err:  # noqa: BLE001 - provider/network errors must not kill the session
                log.exception("KSI %s failed", item["id"])
                _set_state(item, "rejected", f"{type(err).__name__}: {str(err)[:160]}")
                events.emit({"type": "ksi.rejected", "session_id": session_id, "ksi": item})
        for i in agenda(session_id):
            if i["state"] == "queued":
                _set_state(i, "rejected", "stopped: budget or max_ksis reached")
        _emit_agenda(session_id)
        finalize(session)
        m = metrics.compute(session_id)
        m["ksis_run"] = len(history)
        blk = ledger.append("session.done", {"session_id": session_id, "metrics": m}, session_id)
        # Preserve recorded replay status and ledger payloads; classify new live runs.
        status = "done"
        if session["llm_mode"] != "replay" and not s.record:
            if m["requirements_covered"] < m["requirements_total"]:
                status = "budget_exhausted" if queued and (len(history) >= max_ksis or used >= s.token_budget) else "incomplete"
        blackboard.set_session(session_id, status=status)
        events.emit({"type": "session.done", "session_id": session_id, "metrics": m, "status": status,
                     "ledger_head": {"seq": blk["seq"], "hash": blk["hash"]}})
        return m
    except Exception:
        blackboard.set_session(session_id, status="failed")
        raise
    finally:
        events.unsubscribe(listener)
        _running.discard(session_id)
