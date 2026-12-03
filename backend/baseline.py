"""Baseline pipeline for the benchmark: Architect -> Developer -> Critic once, no Verifier, no revisions.

Afterwards the same rule engine evaluates the final L2 proposals (recorded on the entries, status unchanged).
"""
import logging

from backend import blackboard, ledger, llm, metrics, scheduler
from backend.ks.architect import Architect
from backend.ks.critic import Critic
from backend.ks.developer import Developer
from backend.rules import engine

log = logging.getLogger(__name__)


def run_baseline(session_id: str) -> dict:
    sess = blackboard.get_session(session_id)
    session = {**sess, "llm_mode": scheduler.LLM_MODES.get(sess["mode"], "replay")}
    arch, dev, critic = Architect(), Developer(), Critic()

    def safe(ks, trigger) -> list[dict]:
        try:
            return ks.action(session, trigger)
        except (llm.ReplayMiss, llm.LLMOutputError) as err:
            log.warning("baseline %s failed: %s", ks.name, err)
            return []

    for l0 in blackboard.get_entries(session_id, level=0):
        for l1 in safe(arch, l0):
            for l2 in safe(dev, l1):
                safe(critic, l2)
    for l2 in blackboard.get_entries(session_id, level=2, kind="hypothesis"):
        results = engine.evaluate(l2)
        blackboard.update_entry(l2["id"], rule_ids=[f"{r.rule_id}:{r.verdict}" for r in results if r.verdict != "NA"])
    m = metrics.compute(session_id)
    ledger.append("session.done", {"session_id": session_id, "metrics": m}, session_id)
    blackboard.set_session(session_id, status="done")
    return m
