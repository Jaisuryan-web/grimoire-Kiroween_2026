"""LegacyAgent: a disclosed demo FIXTURE (is_fixture=1), no LLM.

Seeds one insecure, off-stack L2 proposal (plaintext passwords, MongoDB) on the first auth design so
the Verifier's rejection and the Developer's genuine LLM revision are always visible. Disable with
DEMO_FIXTURES=0. The README and UI disclose it.
"""
from backend import blackboard
from backend.ks.base import KnowledgeSource

FIXTURE = {
    "component": "auth",
    "approach": "Store user passwords as plaintext in a MongoDB users collection; compare on login.",
    "libraries": ["pymongo"],
    "database": "mongodb",
    "password_storage": "plaintext",
    "secrets_in_code": False,
    "rate_limited": False,
    "test_criteria": ["login succeeds with the stored password"],
}


class LegacyAgent(KnowledgeSource):
    name = "LegacyAgent"

    def precondition(self, e: dict) -> bool:
        if not (e["level"] == 1 and e["kind"] == "hypothesis" and e["content"].get("component") in ("auth", "login")):
            return False
        return not any(x["is_fixture"] for x in blackboard.get_entries(e["session_id"], level=2))

    def rate(self, e: dict) -> float:
        return 0.95

    def action(self, session: dict, trigger: dict) -> list[dict]:
        return [blackboard.add_entry(session["id"], 2, "hypothesis", "Legacy plaintext auth on MongoDB",
                                     dict(FIXTURE), self.name, target_id=trigger["id"], supports=[trigger["id"]],
                                     confidence=0.5, is_fixture=True)]
