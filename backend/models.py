"""Pydantic models: API bodies, LLM output schemas, rule results."""
from typing import Literal

from pydantic import BaseModel, Field


class Entry(BaseModel):
    id: str
    session_id: str
    level: int
    kind: str
    target_id: str | None
    title: str
    content: dict
    author_ks: str
    supports: list[str] = []
    contradicts: list[str] = []
    confidence: float = 0.5
    status: str
    rule_ids: list[str] = []
    is_fixture: bool = False
    created_at: str


class LedgerBlock(BaseModel):
    seq: int
    session_id: str | None
    ts: str
    event_type: str
    payload: dict
    prev_hash: str
    hash: str


class AgendaItem(BaseModel):
    id: str
    session_id: str
    ks: str
    trigger_entry: str
    priority: float
    state: Literal["queued", "running", "done", "rejected"]
    created_at: str
    reason: str | None = None


class SessionCreate(BaseModel):
    spec: Literal["auth", "upload"]
    mode: Literal["replay", "live"] = "replay"


class RunBody(BaseModel):
    max_ksis: int = Field(default=20, ge=1, le=60)


class TamperBody(BaseModel):
    seq: int | None = None
    forge: bool = False


# ---- Recovery Models (Section 1 - Requirement Recovery) ----
class RequirementState(BaseModel):
    """State tracking for a single requirement."""
    state: Literal["Pending", "In Progress", "Recovering", "Covered", "Unresolved"] = "Pending"
    recovery_attempt: int = 0
    recovery_timestamp: str | None = None


class SessionCompletionEvent(BaseModel):
    """Event payload for session completion."""
    session_id: str
    status: Literal["completed", "incomplete", "budget_exhausted", "failed"]
    metrics: dict
    requirement_coverage: list[dict]


class TechnologyConstraints(BaseModel):
    """Parsed technology constraints from tech.md."""
    libraries: list[str]
    databases: list[str]
    raw_text: str


# ---- LLM output schemas (Section 10.4) ----
class ArchHyp(BaseModel):
    target: str = ""
    title: str = Field(max_length=80)
    component: str
    api: str
    data_model: str
    rationale: str
    confidence: float = Field(ge=0, le=1)

class ArchitectOut(BaseModel):
    hypotheses: list[ArchHyp] = Field(min_length=1, max_length=2)


class DevHyp(BaseModel):
    target: str = ""
    title: str
    component: str
    approach: str
    libraries: list[str] = []
    database: str | None = None
    password_storage: str | None = None  # None -> rule verdict UNKNOWN
    secrets_in_code: bool | None = None
    rate_limited: bool | None = None
    test_criteria: list[str] = []
    confidence: float = Field(ge=0, le=1)


class DeveloperOut(BaseModel):
    hypotheses: list[DevHyp] = Field(min_length=1, max_length=1)


class Objection(BaseModel):
    target: str = ""
    reason: str
    severity: Literal["low", "medium", "high"]
    contradicts: str | None = None


class CriticOut(BaseModel):
    objections: list[Objection] = []


class RuleResult(BaseModel):
    rule_id: str
    verdict: Literal["PASS", "FAIL", "UNKNOWN", "NA"]
    severity: Literal["low", "medium", "high"]
    message: str
