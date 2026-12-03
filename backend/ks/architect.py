"""Architect KS: L0 requirement -> L1 design hypotheses (LLM)."""
from backend import blackboard, llm
from backend.ks.base import KnowledgeSource, brief, dumps, system_prompt
from backend.models import ArchitectOut


class Architect(KnowledgeSource):
    name = "Architect"
    uses_llm = True

    def precondition(self, e: dict) -> bool:
        return (e["level"] == 0 and e["kind"] == "fact"
                and not blackboard.get_entries(e["session_id"], level=1, target_id=e["id"]))

    def rate(self, e: dict) -> float:
        return 0.8

    def action(self, session: dict, trigger: dict) -> list[dict]:
        designs = [brief(d, ("component", "api")) for d in blackboard.get_entries(session["id"], level=1)
                   if d["status"] != "superseded"][:3]
        prompt = dumps({"requirement": brief(trigger, ("text",)), "existing_designs": designs})
        out = llm.complete(self.name, system_prompt("architect"), prompt, ArchitectOut,
                           session["llm_mode"], session["id"])
        return [blackboard.add_entry(
            session["id"], 1, "hypothesis", h.title, h.model_dump(exclude={"target", "confidence"}), self.name,
            target_id=trigger["id"], supports=[trigger["id"]], confidence=h.confidence) for h in out.hypotheses]
