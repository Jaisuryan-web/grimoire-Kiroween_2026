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


@lru_cache
def technology_constraints() -> dict:
    """
    Parse tech.md and extract library allow-list and approved databases.
    Cached for performance.
    
    Returns:
        {
            "libraries": ["fastapi", "flask", ...],
            "databases": ["postgresql"],
            "raw_text": "original allow-list section"
        }
    """
    import re
    from backend.config import ROOT
    
    tech_md = ROOT / ".kiro" / "steering" / "tech.md"
    
    try:
        text = tech_md.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {"libraries": [], "databases": [], "raw_text": ""}
    
    # Extract library allow-list
    libs_match = re.search(
        r"Library allow-list[^\n]*\n(.+?)(?:\n\s*\n|Approved database)",
        text,
        re.S
    )
    libs = []
    if libs_match:
        libs = [
            lib.strip()
            for lib in re.split(r"[,\s]+", libs_match.group(1))
            if lib.strip() and lib.strip() not in ("-", "")
        ]
    
    # Extract approved databases
    dbs_match = re.search(r"Approved database[^:]*:\s*(.+)", text)
    dbs = []
    if dbs_match:
        dbs = [
            db.strip()
            for db in re.split(r"[,\s]+", dbs_match.group(1))
            if db.strip()
        ]
    
    return {
        "libraries": libs,
        "databases": dbs,
        "raw_text": f"Approved libraries: {', '.join(libs)}\nApproved databases: {', '.join(dbs)}"
    }


def constraints_prompt() -> str:
    """
    Format technology constraints for inclusion in system prompts.
    
    Returns formatted string ready to append to system prompts.
    """
    tc = technology_constraints()
    return f"""
Technology Constraints (rule ARC-002):
Approved libraries: {', '.join(tc['libraries'])}
Approved databases: {', '.join(tc['databases'])}
Use ONLY these technologies. Proposals with other libraries/databases will be rejected.
""".strip()
