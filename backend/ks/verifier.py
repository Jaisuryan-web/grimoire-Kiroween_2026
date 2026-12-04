"""Verifier KS: deterministic rules, no LLM. Writes L3 decisions and emits rule.fired."""
from backend.config import settings
from backend import blackboard, events
from backend.ks.base import KnowledgeSource
from backend.rules import engine


def _fire(session_id: str, rule_id: str, verdict: str, entry_id: str, message: str) -> None:
    events.emit({"type": "rule.fired", "session_id": session_id, "rule_id": rule_id, "verdict": verdict,
                 "entry_id": entry_id, "message": message})


class Verifier(KnowledgeSource):
    name = "Verifier"

    def precondition(self, e: dict) -> bool:
        return e["level"] == 2 and e["kind"] == "hypothesis" and e["status"] == "open"

    def rate(self, e: dict) -> float:
        return 1.0

    def action(self, session: dict, trigger: dict) -> list[dict]:
        results = engine.evaluate(trigger)
        reject = engine.should_reject(results)
        rule_ids = [f"{r.rule_id}:{r.verdict}" for r in results if r.verdict != "NA"]
        status = "rejected" if reject else "accepted"
        decision = blackboard.add_entry(
            session["id"], 3, "decision", f"{'Reject' if reject else 'Accept'}: {trigger['title']}",
            {"decision": status, "results": [r.model_dump() for r in results]}, self.name,
            target_id=trigger["id"], status=status, rule_ids=rule_ids, confidence=1.0)
        blackboard.update_entry(trigger["id"], status=status, rule_ids=rule_ids)
        for r in results:
            if r.verdict not in ("PASS", "NA"):
                _fire(session["id"], r.rule_id, r.verdict, trigger["id"], r.message)
        if session["llm_mode"] != "replay" and not settings().record:
            from backend.ks.developer import revision_depth, MAX_REVISIONS
            design = blackboard.get_entry(trigger["target_id"])
            req = blackboard.get_entry(design["target_id"]) if design else None
            if req and blackboard.get_requirement_state(req["id"])["state"] == "In Progress":
                if not reject:
                    blackboard.update_requirement_state(req["id"], "Covered")
                else:
                    designs = blackboard.get_entries(session["id"], level=1, target_id=req["id"], status="open")
                    def exhausted(d):
                        proposals = blackboard.get_entries(session["id"], level=2, target_id=d["id"], kind="hypothesis")
                        active = [p for p in proposals if p["status"] != "superseded"]
                        return bool(active) and all(p["status"] == "rejected" and revision_depth(p) >= MAX_REVISIONS for p in active)
                    if designs and all(exhausted(d) for d in designs):
                        for d in designs:
                            blackboard.update_entry(d["id"], status="rejected")
                        count = blackboard.get_requirement_state(req["id"])["recovery_attempt"]
                        blackboard.update_requirement_state(req["id"], "Recovering" if count < 2 else "Unresolved", count < 2)
        return [decision]


def finalize(session: dict, plan_status: tuple[str, ...] = ("accepted",)) -> dict:
    """REQ-001 at session end: one L3 coverage decision for all requirements."""
    cov = engine.requirement_coverage(session["id"], plan_status)
    failed = [c for c in cov if c["verdict"] == "FAIL"]
    entry = blackboard.add_entry(
        session["id"], 3, "decision", f"Requirement coverage: {len(cov) - len(failed)}/{len(cov)}",
        {"decision": "coverage", "results": cov}, "Verifier",
        status="rejected" if failed else "accepted", rule_ids=[f"REQ-001:{'FAIL' if failed else 'PASS'}"],
        confidence=1.0)
    for c in failed:
        _fire(session["id"], "REQ-001", "FAIL", c["l0"], f"{c['message']}: {c['title']}")
    return entry
