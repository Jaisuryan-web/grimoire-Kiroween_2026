"""Architect KS: L0 requirement -> L1 design hypotheses (LLM)."""
from backend.config import settings
from backend import blackboard, llm
from backend.ks.base import KnowledgeSource, brief, dumps, system_prompt
from backend.models import ArchitectOut


class Architect(KnowledgeSource):
    name = "Architect"
    uses_llm = True

    def precondition(self, e: dict) -> bool:
        return (e["level"] == 0 and e["kind"] == "fact"
                and (e["content"].get("state") == "Recovering" or not blackboard.get_entries(e["session_id"], level=1, target_id=e["id"])))

    def rate(self, e: dict) -> float:
        return 0.8

    def action(self, session: dict, trigger: dict) -> list[dict]:
        designs = [brief(d, ("component", "api")) for d in blackboard.get_entries(session["id"], level=1)
                   if d["status"] != "superseded"][:3]
        prompt = dumps({"requirement": brief(trigger, ("text",)), "existing_designs": designs})
        recovery = session["llm_mode"] != "replay" and not settings().record
        state = blackboard.get_requirement_state(trigger["id"])
        recovering = recovery and state["state"] == "Recovering"
        old = blackboard.get_entries(session["id"], level=1, target_id=trigger["id"])
        system = system_prompt("architect")
        if recovery:
            from backend.ks.base import constraints_prompt
            system += "\n" + constraints_prompt()
        if recovering:
            from backend.ks.developer import rejection_messages
            prompt = dumps({"requirement": brief(trigger, ("text",)), "failed_designs": [brief(d, ("component", "api", "data_model")) for d in old],
                            "rejection_messages": [m for d in old for p in blackboard.get_entries(session["id"], level=2, target_id=d["id"]) for m in rejection_messages(p["id"])]})
            system += "\nProduce a materially different design addressing all rejection messages."
        out = llm.complete(self.name, system, prompt, ArchitectOut,
                           session["llm_mode"], session["id"])
        hypotheses = out.hypotheses
        if recovering:
            def signature(c):
                return tuple(" ".join(str(c.get(k, "")).lower().split()) for k in ("component", "api", "data_model"))
            signatures = {signature(d["content"]) for d in old}
            hypotheses = [h for h in hypotheses if signature(h.model_dump()) not in signatures]
            if not hypotheses:
                # A duplicate-only response is a failed architectural attempt.
                if state["recovery_attempt"] == 2:
                    blackboard.update_requirement_state(trigger["id"], "Unresolved")
                else:
                    blackboard.update_requirement_state(trigger["id"], "In Progress")
                    blackboard.update_requirement_state(trigger["id"], "Recovering", True)
                return []
        entries = [blackboard.add_entry(
            session["id"], 1, "hypothesis", h.title, h.model_dump(exclude={"target", "confidence"}), self.name,
            target_id=trigger["id"], supports=[trigger["id"]], confidence=h.confidence) for h in hypotheses]
        if recovery and entries and state["state"] in ("Pending", "Recovering"):
            blackboard.update_requirement_state(trigger["id"], "In Progress")
        return entries
