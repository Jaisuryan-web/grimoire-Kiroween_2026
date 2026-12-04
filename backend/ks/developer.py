"""Developer KS: L1 design -> L2 implementation; revises rejected L2 entries (LLM)."""
from backend.config import settings
from backend import blackboard, llm
from backend.ks.base import KnowledgeSource, brief, dumps, system_prompt
from backend.models import DeveloperOut

MAX_REVISIONS = 2


def revision_depth(e: dict) -> int:
    depth = 0
    while e and e["content"].get("revises"):
        depth += 1
        e = blackboard.get_entry(e["content"]["revises"])
    return depth


def rejection_messages(l2_id: str) -> list[str]:
    msgs = []
    for d in blackboard.get_entries(blackboard.get_entry(l2_id)["session_id"], level=3, target_id=l2_id):
        msgs += [f"{r['rule_id']} {r['verdict']}: {r['message']}" for r in d["content"].get("results", [])
                 if r["verdict"] in ("FAIL", "UNKNOWN")]
    return msgs


class Developer(KnowledgeSource):
    name = "Developer"
    uses_llm = True

    def precondition(self, e: dict) -> bool:
        if e["level"] == 1 and e["kind"] == "hypothesis" and e["status"] == "open":
            return not blackboard.get_entries(e["session_id"], level=2, kind="hypothesis", target_id=e["id"])
        if e["level"] == 2 and e["kind"] == "hypothesis" and e["status"] == "rejected":
            return revision_depth(e) < MAX_REVISIONS
        return False

    def rate(self, e: dict) -> float:
        return 0.9 if e["level"] == 2 else 0.7

    def action(self, session: dict, trigger: dict) -> list[dict]:
        old = trigger if trigger["level"] == 2 else None
        l1 = blackboard.get_entry(old["target_id"]) if old else trigger
        reqs = [brief(r, ("text",)) for r in blackboard.get_entries(session["id"], level=0)]
        payload = {"design": brief(l1, ("component", "api", "data_model")), "requirements": reqs}
        if old:
            payload["previous_proposal"] = brief(old, ("approach", "libraries", "database", "password_storage"))
            payload["rejection_messages"] = rejection_messages(old["id"])
        system = system_prompt("developer")
        if session["llm_mode"] != "replay" and not settings().record:
            from backend.ks.base import constraints_prompt
            system += "\n" + constraints_prompt()
        out = llm.complete(self.name, system, dumps(payload), DeveloperOut,
                           session["llm_mode"], session["id"])
        h = out.hypotheses[0]
        content = h.model_dump(exclude={"target", "confidence"})
        if old:
            content["revises"] = old["id"]
        new = blackboard.add_entry(session["id"], 2, "hypothesis", h.title, content, self.name,
                                   target_id=l1["id"], supports=[l1["id"]], confidence=h.confidence)
        if old:
            blackboard.update_entry(old["id"], status="superseded")
        return [new]
