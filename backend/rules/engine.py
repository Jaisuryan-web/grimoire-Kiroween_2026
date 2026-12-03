"""Deterministic rule engine. Rule metadata comes from .kiro/steering/rules.md; no LLM here.

Structured content_json fields first, keyword fallback second, otherwise UNKNOWN (never PASS).
"""
import re
import sys
from dataclasses import dataclass
from functools import lru_cache
from typing import Callable

from backend import blackboard
from backend.config import ROOT
from backend.models import RuleResult

RULES_MD = ROOT / ".kiro" / "steering" / "rules.md"
TECH_MD = ROOT / ".kiro" / "steering" / "tech.md"
BAD_STORAGE = {"plaintext", "md5", "sha1", "none"}
GOOD_STORAGE = {"bcrypt", "argon2", "scrypt"}
SECRET_LITERAL = re.compile(r"(api[_-]?key|secret|password|token)\s*[=:]\s*['\"][^'\"]{4,}", re.I)


@dataclass(frozen=True)
class Rule:
    id: str
    level: int
    field: str
    condition: str
    severity: str
    message: str


@lru_cache
def load_rules() -> dict[str, Rule]:
    """Parse the markdown table (skip header and separator rows)."""
    rules = {}
    for line in RULES_MD.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 6 or cells[0] in ("id", "") or set(cells[0]) <= {"-"}:
            continue
        rules[cells[0]] = Rule(cells[0], int(cells[1]), cells[2], cells[3], cells[4], cells[5])
    return rules


@lru_cache
def allow_list() -> tuple[frozenset, frozenset]:
    """Libraries and databases approved in tech.md."""
    text = TECH_MD.read_text(encoding="utf-8")
    libs = re.search(r"Library allow-list[^\n]*\n(.+?)(?:\n\s*\n|$)", text, re.S)
    dbs = re.search(r"Approved database[^:]*:\s*(.+)", text)
    split = lambda s: frozenset(x.strip().lower() for x in re.split(r"[,\s]+", s) if x.strip())
    return split(libs.group(1) if libs else ""), split(dbs.group(1) if dbs else "")


def _base(name: str) -> str:
    return re.split(r"[\[<>=~! ]", name.strip().lower(), maxsplit=1)[0]


def _norm_lib(name: str) -> str:
    """psycopg2-binary -> psycopg, argon2 -> argon."""
    return re.sub(r"\d*(-binary)?$", "", _base(name))


def lib_allowed(name: str) -> bool:
    if not _base(name) or _base(name) in sys.stdlib_module_names:
        return True
    n = _norm_lib(name)
    return any(_norm_lib(a) == n or _norm_lib(a.split("-")[0]) == n for a in allow_list()[0])


def _text(c: dict) -> str:
    return " ".join(str(c.get(k, "")) for k in ("approach", "title", "api", "data_model")).lower()


# Each check returns (verdict, detail). ctx = {"entry": e} plus blackboard access.
def sec_001(e: dict) -> tuple[str, str]:
    c = e["content"]
    if c.get("component") not in ("auth", "login"):
        return "NA", "not an auth/login component"
    ps = (c.get("password_storage") or "").lower()
    if ps == "not_applicable":
        return "NA", "declared not applicable"
    if ps in BAD_STORAGE:
        return "FAIL", f"password_storage={ps}"
    if ps in GOOD_STORAGE:
        return "PASS", f"password_storage={ps}"
    t = _text(c)
    if any(k in t for k in GOOD_STORAGE):
        return "PASS", "keyword evidence of strong hashing"
    if any(k in t for k in ("plaintext", "md5", "sha1")):
        return "FAIL", "keyword evidence of weak storage"
    return "UNKNOWN", "no password_storage evidence"


def sec_002(e: dict) -> tuple[str, str]:
    c = e["content"]
    if c.get("secrets_in_code") is True:
        return "FAIL", "secrets_in_code=true"
    if SECRET_LITERAL.search(str(c.get("approach", ""))):
        return "FAIL", "approach contains a key literal"
    if c.get("secrets_in_code") is False:
        return "PASS", "secrets_in_code=false"
    if any(k in _text(c) for k in ("env", "environment variable", "secrets manager", "vault")):
        return "PASS", "keyword evidence of env secrets"
    return "UNKNOWN", "no secrets_in_code evidence"


def sec_003(e: dict) -> tuple[str, str]:
    c = e["content"]
    if c.get("component") not in ("auth", "login", "upload"):
        return "NA", "component not rate-limit sensitive"
    if c.get("rate_limited") is False:
        return "FAIL", "rate_limited=false"
    if c.get("rate_limited") is True:
        return "PASS", "rate_limited=true"
    if any(k in _text(c) for k in ("rate limit", "rate-limit", "slowapi", "throttl")):
        return "PASS", "keyword evidence of rate limiting"
    return "UNKNOWN", "no rate_limited evidence"


def arc_001(e: dict) -> tuple[str, str]:
    l1 = blackboard.get_entry(e["target_id"]) if e.get("target_id") else None
    if not l1 or l1["level"] != 1:
        return "UNKNOWN", "target L1 not found"
    if l1["status"] in ("rejected", "superseded"):
        return "FAIL", f"target L1 is {l1['status']}"
    for cid in e.get("contradicts", []):
        other = blackboard.get_entry(cid)
        if other and other["level"] == 1 and other["status"] == "accepted":
            return "FAIL", f"contradicts accepted design {blackboard.local_id(cid)}"
    return "PASS", "consistent with design"


def arc_002(e: dict) -> tuple[str, str]:
    c = e["content"]
    bad = [lib for lib in c.get("libraries") or [] if not lib_allowed(lib)]
    db = (c.get("database") or "").lower()
    if db and db != "none" and db not in allow_list()[1]:
        bad.append(f"database {db}")
    if bad:
        return "FAIL", "not approved: " + ", ".join(bad)
    if not db and c.get("component") in ("storage", "auth"):
        return "UNKNOWN", "database missing"
    return "PASS", "libraries and database approved"


def con_001(e: dict) -> tuple[str, str]:
    for other in blackboard.get_entries(e["session_id"], level=2, kind="hypothesis", status="open",
                                        target_id=e.get("target_id")):
        if other["id"] != e["id"] and (other["id"] in e.get("contradicts", []) or e["id"] in other["contradicts"]):
            return "FAIL", f"conflicts with {blackboard.local_id(other['id'])}"
    return "PASS", "no open conflict"


def tst_001(e: dict) -> tuple[str, str]:
    return ("FAIL", "test_criteria empty") if not e["content"].get("test_criteria") else ("PASS", "has test criteria")


CHECKS: dict[str, Callable[[dict], tuple[str, str]]] = {
    "SEC-001": sec_001, "SEC-002": sec_002, "SEC-003": sec_003, "ARC-001": arc_001,
    "ARC-002": arc_002, "CON-001": con_001, "TST-001": tst_001,
}


def evaluate(entry: dict) -> list[RuleResult]:
    """Run every level-2 rule on one L2 hypothesis."""
    out = []
    for rid, rule in load_rules().items():
        if rid not in CHECKS:
            continue
        verdict, detail = CHECKS[rid](entry)
        msg = rule.message if verdict in ("FAIL", "UNKNOWN") else detail
        out.append(RuleResult(rule_id=rid, verdict=verdict, severity=rule.severity,
                              message=f"{msg} ({detail})" if verdict in ("FAIL", "UNKNOWN") else msg))
    return out


def should_reject(results: list[RuleResult]) -> bool:
    """Reject on any high/medium FAIL or any high UNKNOWN."""
    return any((r.verdict == "FAIL" and r.severity in ("high", "medium")) or
               (r.verdict == "UNKNOWN" and r.severity == "high") for r in results)


def requirement_coverage(session_id: str, plan_status: tuple[str, ...] = ("accepted",)) -> list[dict]:
    """REQ-001: every L0 needs an L2 in the final plan reachable through an L1."""
    rule = load_rules()["REQ-001"]
    l2_by_l1: dict[str, list] = {}
    for l2 in blackboard.get_entries(session_id, level=2, kind="hypothesis"):
        l2_by_l1.setdefault(l2["target_id"], []).append(l2)
    out = []
    for l0 in blackboard.get_entries(session_id, level=0):
        l1s = blackboard.get_entries(session_id, level=1, target_id=l0["id"])
        covered = any(l2["status"] in plan_status for l1 in l1s for l2 in l2_by_l1.get(l1["id"], []))
        out.append({"l0": l0["id"], "title": l0["title"], "verdict": "PASS" if covered else "FAIL",
                    "severity": rule.severity, "message": "covered" if covered else rule.message})
    return out
