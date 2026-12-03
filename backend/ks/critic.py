"""Critic KS: challenges new L2 hypotheses with objections and contradicts links (LLM)."""
from backend import blackboard, llm
from backend.ks.base import KnowledgeSource, brief, dumps, system_prompt
from backend.models import CriticOut

FIELDS = ("component", "approach", "libraries", "database")


class Critic(KnowledgeSource):
    name = "Critic"
    uses_llm = True

    def precondition(self, e: dict) -> bool:
        return e["level"] == 2 and e["kind"] == "hypothesis" and e["status"] in ("open", "accepted")

    def rate(self, e: dict) -> float:
        return 0.6

    def action(self, session: dict, trigger: dict) -> list[dict]:
        l1 = blackboard.get_entry(trigger["target_id"])
        l0 = blackboard.get_entry(l1["target_id"]) if l1 and l1["target_id"] else None
        others = [o for o in blackboard.get_entries(session["id"], level=2, kind="hypothesis", status="open",
                                                    target_id=trigger["target_id"]) if o["id"] != trigger["id"]]
        prompt = dumps({"hypothesis": brief(trigger, FIELDS),
                        "design": brief(l1, ("component", "api")) if l1 else None,
                        "requirement": brief(l0, ("text",)) if l0 else None,
                        "other_open_hypotheses": [brief(o, FIELDS) for o in others[:3]]})
        out = llm.complete(self.name, system_prompt("critic"), prompt, CriticOut, session["llm_mode"], session["id"])
        valid = {blackboard.local_id(o["id"]): o["id"] for o in others}
        written = []
        for ob in out.objections[:3]:
            other = valid.get(blackboard.local_id(ob.contradicts or ""))
            written.append(blackboard.add_entry(
                session["id"], 2, "objection", f"Objection: {ob.reason[:70]}", ob.model_dump(exclude={"target"}),
                self.name, target_id=trigger["id"], contradicts=[other] if other else [],
                confidence={"low": 0.3, "medium": 0.6, "high": 0.9}[ob.severity]))
            if other:
                links = sorted(set(trigger["contradicts"]) | {other})
                trigger = blackboard.update_entry(trigger["id"], contradicts=links)
        return written
