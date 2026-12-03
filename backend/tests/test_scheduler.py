from hypothesis import HealthCheck, given, settings, strategies as st

from backend import blackboard, clock, db, ledger, scheduler, service
from backend.ks.base import KnowledgeSource


class Spawner(KnowledgeSource):
    """Fans out forever: every entry spawns a child. Only max_ksis can stop it."""
    name = "Spawner"

    def precondition(self, e):
        return True

    def rate(self, e):
        return 0.5

    def action(self, session, trigger):
        return [blackboard.add_entry(session["id"], min(trigger["level"] + 1, 3), "hypothesis", "child", {},
                                     self.name, target_id=trigger["id"])]


@settings(max_examples=15, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(st.integers(1, 4), st.integers(1, 12))
def test_terminates_and_respects_max_ksis(n_facts, max_ksis):
    db.init_schema(fresh=True)
    clock.reset()
    s = blackboard.create_session("auth", "local")
    for i in range(n_facts):
        blackboard.add_entry(s["id"], 0, "fact", f"F{i}", {"text": "x"}, "Spec", status="accepted")
    m = scheduler.run_session(s["id"], max_ksis, ks_list=[Spawner()], delay=0)
    assert m["ksis_run"] <= max_ksis
    assert sum(1 for i in scheduler.agenda(s["id"]) if i["state"] in ("done",)) <= max_ksis


def test_priority_formula():
    e = {"level": 2, "created_at": "2026-01-01T00:00:00+00:00"}
    assert scheduler.priority(Spawner(), e, "2026-01-01T00:00:00+00:00") == 0.6
    assert scheduler.priority(Spawner(), e, "2026-01-01T00:05:00+00:00") == 0.3
    assert scheduler.priority(Spawner(), e, "2026-01-01T01:00:00+00:00") == 0.0


def test_pick_tiebreak_and_cooldown():
    q = [{"ks": "B", "trigger_entry": "t1", "priority": 1.0, "created_at": "a"},
         {"ks": "A", "trigger_entry": "t2", "priority": 1.0, "created_at": "a"},
         {"ks": "C", "trigger_entry": "t3", "priority": 0.5, "created_at": "a"}]
    assert scheduler._pick(q, [])["ks"] == "A"
    assert scheduler._pick(q, [("A", "t2")])["ks"] == "B"
    assert scheduler._pick(q[:1], [("B", "t1")])["ks"] == "B"


def test_full_auth_flow_rejects_fixture_then_accepts_revision(fake_llm):
    s = service.create_session("auth", "local")
    m = scheduler.run_session(s["id"], 40, delay=0)
    l2 = blackboard.get_entries(s["id"], level=2, kind="hypothesis")
    fixture = next(e for e in l2 if e["is_fixture"])
    assert fixture["status"] == "superseded"
    assert "SEC-001:FAIL" in fixture["rule_ids"] and "ARC-002:FAIL" in fixture["rule_ids"]
    revision = next(e for e in l2 if e["content"].get("revises") == fixture["id"])
    assert revision["status"] == "accepted"
    assert m["rejections"] >= 1 and m["requirements_covered"] == m["requirements_total"] == 4
    assert ledger.verify_chain()["ok"]
    plan = service.verified_plan(s["id"])
    assert "SEC-001 PASS" in plan and "grimoire-ledger-anchor seq=" in plan


def test_same_inputs_same_head(fake_llm):
    heads = []
    for _ in range(2):
        db.init_schema(fresh=True)
        clock.reset()
        s = service.create_session("auth", "local")
        scheduler.run_session(s["id"], 40, delay=0)
        heads.append(ledger.head())
    assert heads[0] == heads[1]
