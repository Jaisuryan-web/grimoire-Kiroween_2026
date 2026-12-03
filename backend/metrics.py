"""Session counts for the UI header and the benchmark."""
from backend import blackboard
from backend.rules import engine


def compute(session_id: str) -> dict:
    """Counts from the blackboard. Violations are FAIL verdicts on L2 proposals in the final plan."""
    sess = blackboard.get_session(session_id) or {}
    entries = blackboard.get_entries(session_id)
    l2 = [e for e in entries if e["level"] == 2 and e["kind"] == "hypothesis"]
    decisions = [e for e in entries if e["level"] == 3 and e["content"].get("decision") in ("accepted", "rejected")]
    baseline = sess.get("pipeline") == "baseline"
    plan = [e for e in l2 if e["status"] != "superseded"] if baseline else [e for e in l2 if e["status"] == "accepted"]
    violations = sum(1 for e in plan for r in engine.evaluate(e) if r.verdict == "FAIL")
    conflict_links = [e for e in entries if e["level"] == 2 and e["contradicts"]]
    resolved = [e for e in conflict_links
                if any((blackboard.get_entry(c) or {}).get("status") != "open" for c in e["contradicts"])
                and not baseline]
    coverage = engine.requirement_coverage(session_id, ("open", "accepted") if baseline else ("accepted",))
    unknowns = sum(1 for d in decisions for r in d["content"]["results"] if r["verdict"] == "UNKNOWN")
    return {
        "proposals": sum(1 for e in entries if e["kind"] == "hypothesis"),
        "objections": sum(1 for e in entries if e["kind"] == "objection"),
        "rejections": sum(1 for d in decisions if d["content"]["decision"] == "rejected"),
        "accepted": sum(1 for d in decisions if d["content"]["decision"] == "accepted"),
        "conflicts": len(conflict_links),
        "conflicts_resolved": len(resolved),
        "unknowns": unknowns,
        "violations_remaining": violations,
        "requirements_covered": sum(1 for c in coverage if c["verdict"] == "PASS"),
        "requirements_total": len(coverage),
        "fixtures": sum(1 for e in entries if e["is_fixture"]),
        "llm_calls": sess.get("llm_calls", 0),
        "tokens": sess.get("tokens", 0),
    }
