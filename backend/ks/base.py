"""Knowledge source base class and shared helpers."""
import json
from abc import ABC, abstractmethod
from functools import lru_cache

from backend import blackboard
from backend.config import ROOT

PROMPTS = ROOT / "backend" / "prompts"


@lru_cache
def system_prompt(name: str) -> str:
    return (PROMPTS / f"{name}.txt").read_text(encoding="utf-8")


def brief(e: dict, fields: tuple[str, ...] = ()) -> dict:
    """Compact, session-independent view of an entry for LLM prompts."""
    out = {"id": blackboard.local_id(e["id"]), "title": e["title"]}
    out.update({f: e["content"][f] for f in fields if f in e["content"]})
    return out


def dumps(obj) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False)


class KnowledgeSource(ABC):
    """A Hearsay-II knowledge source: precondition -> rated KSI -> action on the blackboard."""
    name = "KS"
    uses_llm = False

    @abstractmethod
    def precondition(self, e: dict) -> bool:
        """True when this entry should create a KSI for this KS."""

    @abstractmethod
    def rate(self, e: dict) -> float:
        """Base rating in [0, 1] before level weight and staleness."""

    @abstractmethod
    def action(self, session: dict, trigger: dict) -> list[dict]:
        """Run the KSI; return entries written."""
