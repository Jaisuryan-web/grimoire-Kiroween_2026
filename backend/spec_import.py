"""Parse a Kiro/EARS requirements.md: numbered acceptance criteria become L0 facts."""
import re
from pathlib import Path

from backend import blackboard
from backend.config import ROOT

DEMO_SPECS = ROOT / "demo" / "specs"
_CRITERION = re.compile(r"^\s*\d+\.\s+(.+?)\s*$")


def parse(text: str) -> tuple[str, list[str]]:
    """Return (title, criteria). Title is the first '# ' heading."""
    title = next((ln[2:].strip() for ln in text.splitlines() if ln.startswith("# ")), "Untitled spec")
    return title, [m.group(1) for ln in text.splitlines() if (m := _CRITERION.match(ln))]


def safe_path(path: str) -> Path:
    """Only files inside the workspace (which includes demo/specs) may be imported."""
    p = Path(path)
    p = (p if p.is_absolute() else ROOT / p).resolve()
    if not p.is_relative_to(ROOT) or p.suffix.lower() != ".md" or not p.is_file():
        raise ValueError(f"spec path not allowed or missing: {path}")
    return p


def import_spec(path: Path, spec_name: str, mode: str, pipeline: str = "grimoire",
                provider: str = "", model: str = "") -> dict:
    """Create a session and write one L0 fact per acceptance criterion."""
    title, criteria = parse(path.read_text(encoding="utf-8"))
    if not criteria:
        raise ValueError("no numbered acceptance criteria found")
    s = blackboard.create_session(spec_name, mode, pipeline, provider, model)
    for i, text in enumerate(criteria, 1):
        blackboard.add_entry(s["id"], 0, "fact", f"REQ {i}: {text[:90]}", {"text": text, "spec": title},
                             "Spec", status="accepted", confidence=1.0)
    return {**s, "title": title, "requirements": len(criteria)}


def demo_spec(name: str) -> Path:
    if name not in ("auth", "upload"):
        raise ValueError("spec must be auth or upload")
    return DEMO_SPECS / name / "requirements.md"
