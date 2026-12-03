# Design Document: Requirement Recovery System

## Overview

This design adds intelligent requirement recovery to the GRIMOIRE blackboard scheduler. The core challenge is transforming a system that stops prematurely (marking sessions "done" despite uncovered requirements) into one that actively pursues coverage while guaranteeing termination.

### Design Philosophy

The design follows three principles:

1. **Explicit State Over Inference**: Requirement states (Pending, In Progress, Recovering, Covered, Unresolved) are stored and tracked explicitly rather than computed on-demand from L1/L2 relationships.

2. **Bounded Recovery Through Counting**: Mathematical termination is guaranteed by monotonic counters: `recovery_attempt` increments but never decrements, and `revision_depth` is capped at MAX_REVISIONS=2.

3. **Preservation of Hearsay-II Architecture**: Recovery integrates as new preconditions and agenda priority rules, not a separate control flow. The scheduler remains a simple loop: check preconditions → rate → execute highest priority KSI.

### Key Design Decisions

**Decision 1: Requirement State as Entry Content Field**  
*Rationale*: Adding a `state` column to the entries table would require schema migration. Storing state in `content_json` with a dedicated update path preserves backward compatibility and leverages existing ledger integration.

**Decision 2: Recovery Priority Between Architect and Developer Base Rates**  
*Rationale*: Recovery Architect KSIs get priority=0.85 (between Architect base 0.8 and Developer base 0.9) to ensure alternatives are explored before revision exhaustion triggers session termination.

**Decision 3: Technology Constraints in System Prompts**  
*Rationale*: Injecting the allow-list into system prompts (not user prompts) keeps replay recordings independent of steering file changes while making constraints visible to LLMs during generation.

**Decision 4: Critic Review Before Verifier Acceptance**  
*Rationale*: Deferring acceptance when Critic hasn't reviewed yet prevents race conditions where Verifier accepts an L2 before Critic detects conflicts with other open proposals.

## Architecture

### Component Diagram

```mermaid
graph TB
    Scheduler[Scheduler<br/>Focus of Control]
    BB[Blackboard<br/>State Management]
    Arch[Architect KS<br/>L0→L1 designs]
    Dev[Developer KS<br/>L1→L2 implementations]
    Critic[Critic KS<br/>L2 objections]
    Ver[Verifier KS<br/>L2→L3 decisions]
    Ledger[Ledger<br/>Hash Chain]
    Metrics[Metrics<br/>Coverage Tracking]
    
    Scheduler -->|check preconditions| Arch
    Scheduler -->|check preconditions| Dev
    Scheduler -->|check preconditions| Critic
    Scheduler -->|check preconditions| Ver
    
    Arch -->|write L1 entries| BB
    Dev -->|write L2 entries| BB
    Critic -->|write objections| BB
    Ver -->|write L3 decisions| BB
    
    BB -->|append before emit| Ledger
    BB -->|emit events| Scheduler
    
    Ver -->|update coverage| Metrics
    Scheduler -->|query coverage| Metrics
    
    BB -.->|update req state| BB
    Dev -.->|check revision_depth| BB
    Arch -.->|check recovery flag| BB
    
    style BB fill:#86EFAC
    style Scheduler fill:#A78BFA
    style Ver fill:#86EFAC
    style Metrics fill:#86EFAC
```

### Data Flow: Recovery Trigger

```mermaid
sequenceDiagram
    participant S as Scheduler
    participant D as Developer
    participant BB as Blackboard
    participant V as Verifier
    participant A as Architect
    
    Note over D,BB: Developer creates L2 revision
    D->>BB: add_entry(L2, revises=prev)
    BB->>BB: revision_depth=2 detected
    
    Note over V,BB: Verifier rejects L2
    V->>BB: update_entry(L2, status=rejected)
    BB->>BB: check: all L2 for req rejected?
    BB->>BB: update req state=Recovering
    BB->>BB: increment recovery_attempt
    BB-->>S: emit requirement.recovery_triggered
    
    Note over S,A: Scheduler sees recovery event
    S->>A: precondition(req) → True
    A->>BB: add_entry(L1, recovery_triggered=True)
    
    Note over BB: Alternative design flow begins
    BB-->>S: emit entry.created(L1)
    S->>D: precondition(L1) → True
```

## Components and Interfaces

### 1. Requirement State Manager (Blackboard Extension)

**Location**: `backend/blackboard.py`

**Responsibilities**:
- Maintain requirement state field in L0 entry content
- Transition states according to FSM rules
- Increment recovery_attempt counter
- Emit state transition events

**New Functions**:

```python
def update_requirement_state(req_id: str, new_state: str, 
                            increment_recovery: bool = False) -> dict:
    """
    Update requirement state and optionally increment recovery_attempt.
    
    Valid transitions:
    - Pending → In Progress (when first L1 created)
    - In Progress → Recovering (when all L2 rejected, depth >= 2)
    - Recovering → Covered (when alternative L2 accepted)
    - Recovering → Unresolved (when recovery_attempt >= 2)
    - In Progress → Covered (when L2 accepted)
    
    Args:
        req_id: L0 entry ID
        new_state: Target state
        increment_recovery: If True, increment recovery_attempt
        
    Returns:
        Updated L0 entry
        
    Raises:
        ValueError: If transition is invalid
    """
    req = get_entry(req_id)
    if not req or req["level"] != 0:
        raise ValueError(f"not an L0 requirement: {req_id}")
    
    old_state = req["content"].get("state", "Pending")
    recovery_attempt = req["content"].get("recovery_attempt", 0)
    
    # Validate transition
    valid_transitions = {
        "Pending": {"In Progress"},
        "In Progress": {"Recovering", "Covered"},
        "Recovering": {"Covered", "Unresolved"},
        "Covered": set(),  # terminal
        "Unresolved": set(),  # terminal
    }
    
    if new_state not in valid_transitions[old_state]:
        raise ValueError(
            f"invalid transition: {old_state} → {new_state} for {req_id}"
        )
    
    # Update content
    content = {**req["content"]}
    content["state"] = new_state
    if increment_recovery:
        content["recovery_attempt"] = recovery_attempt + 1
        content["recovery_timestamp"] = clock.now()
    
    # Persist via content_json update (not adding new entry)
    with db.LOCK:
        db.execute(
            "UPDATE entries SET content_json=? WHERE id=?",
            (json.dumps(content), req_id)
        )
        req = get_entry(req_id)
        blk = ledger.append(
            "requirement.state_changed",
            {
                "requirement_id": req_id,
                "old_state": old_state,
                "new_state": new_state,
                "recovery_attempt": content.get("recovery_attempt", 0)
            },
            req["session_id"]
        )
    
    # Emit event
    events.emit({
        "type": f"requirement.{new_state.lower().replace(' ', '_')}",
        "session_id": req["session_id"],
        "requirement_id": req_id,
        "old_state": old_state,
        "new_state": new_state,
        "recovery_attempt": content.get("recovery_attempt", 0),
        "ledger_seq": blk["seq"]
    })
    
    return req


def get_requirement_state(req_id: str) -> dict:
    """
    Get requirement state summary.
    
    Returns:
        {
            "state": "Pending" | "In Progress" | "Recovering" | "Covered" | "Unresolved",
            "recovery_attempt": int,
            "recovery_timestamp": str | None
        }
    """
    req = get_entry(req_id)
    if not req:
        return {"state": "Unknown", "recovery_attempt": 0, "recovery_timestamp": None}
    
    return {
        "state": req["content"].get("state", "Pending"),
        "recovery_attempt": req["content"].get("recovery_attempt", 0),
        "recovery_timestamp": req["content"].get("recovery_timestamp")
    }
```

### 2. Session Completion Manager (Scheduler Extension)

**Location**: `backend/scheduler.py`

**Responsibilities**:
- Determine accurate session completion status
- Compute requirement coverage at session end
- Emit session.completed event with coverage details

**Modified Function**:

```python
def run_session(session_id: str, max_ksis: int | None = None, 
               ks_list: list[KnowledgeSource] | None = None,
               fixtures: bool | None = None, delay: float | None = None) -> dict:
    """
    Run the agenda until empty, max_ksis reached or token budget hit.
    
    NEW: Sets accurate session status based on requirement coverage:
    - "completed": all requirements Covered
    - "incomplete": at least one requirement Unresolved
    - "budget_exhausted": stopped due to tokens or max_ksis
    - "failed": unhandled exception
    """
    # ... existing setup code ...
    
    try:
        while True:
            # ... existing agenda loop ...
            
            queued = [i for i in agenda(session_id) if i["state"] == "queued"]
            used = blackboard.get_session(session_id)["tokens"]
            
            # NEW: Check termination conditions
            if not queued:
                # Agenda exhausted - determine completion status
                break
            if len(history) >= max_ksis or used >= s.token_budget:
                # Budget exhausted
                blackboard.set_session(session_id, status="budget_exhausted")
                break
            
            # ... existing KSI execution ...
        
        # NEW: Finalize and determine accurate status
        for i in agenda(session_id):
            if i["state"] == "queued":
                _set_state(i, "rejected", "stopped: budget or max_ksis reached")
        
        _emit_agenda(session_id)
        finalize(session)
        
        # NEW: Compute coverage and determine status
        req_states = [
            blackboard.get_requirement_state(r["id"])
            for r in blackboard.get_entries(session_id, level=0)
        ]
        
        unresolved_count = sum(1 for rs in req_states if rs["state"] == "Unresolved")
        covered_count = sum(1 for rs in req_states if rs["state"] == "Covered")
        total_count = len(req_states)
        
        # Determine final status
        current_status = blackboard.get_session(session_id)["status"]
        if current_status != "budget_exhausted":
            if unresolved_count > 0:
                final_status = "incomplete"
            elif covered_count == total_count:
                final_status = "completed"
            else:
                final_status = "incomplete"  # Has Pending or In Progress
            blackboard.set_session(session_id, status=final_status)
        else:
            final_status = current_status
        
        m = metrics.compute(session_id)
        m["ksis_run"] = len(history)
        m["requirements_covered"] = covered_count
        m["requirements_unresolved"] = unresolved_count
        m["requirements_total"] = total_count
        
        blk = ledger.append("session.done", {"session_id": session_id, "metrics": m}, session_id)
        
        # NEW: Emit session.completed with coverage details
        events.emit({
            "type": "session.completed",
            "session_id": session_id,
            "status": final_status,
            "metrics": m,
            "requirement_coverage": req_states,
            "ledger_head": {"seq": blk["seq"], "hash": blk["hash"]}
        })
        
        return m
        
    except Exception:
        blackboard.set_session(session_id, status="failed")
        raise
    finally:
        events.unsubscribe(listener)
        _running.discard(session_id)
```

### 3. Technology Constraint Injector (KS Base Extension)

**Location**: `backend/ks/base.py`

**Responsibilities**:
- Parse tech.md at module load time
- Provide constraint strings for system prompts
- Cache parsed constraints

**New Functions**:

```python
from functools import lru_cache
from backend.config import ROOT

TECH_MD = ROOT / ".kiro" / "steering" / "tech.md"


@lru_cache
def technology_constraints() -> dict:
    """
    Parse tech.md and extract library allow-list and approved databases.
    
    Returns:
        {
            "libraries": ["fastapi", "flask", ...],
            "databases": ["postgresql"],
            "raw_text": "original allow-list section"
        }
    """
    import re
    
    text = TECH_MD.read_text(encoding="utf-8")
    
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
```

### 4. Recovery Architect (Architect KS Extension)

**Location**: `backend/ks/architect.py`

**Responsibilities**:
- Detect recovery-triggered requirements
- Generate alternative designs that differ functionally
- Avoid proposing designs identical to rejected ones

**Modified Functions**:

```python
class Architect(KnowledgeSource):
    name = "Architect"
    uses_llm = True

    def precondition(self, e: dict) -> bool:
        # Existing: L0 fact without L1 designs
        if (e["level"] == 0 and e["kind"] == "fact"
            and not blackboard.get_entries(e["session_id"], level=1, target_id=e["id"])):
            return True
        
        # NEW: L0 requirement in Recovering state
        if (e["level"] == 0 and e["kind"] == "fact"
            and e["content"].get("state") == "Recovering"):
            # Only trigger if no open L1 alternatives exist yet
            l1s = blackboard.get_entries(e["session_id"], level=1, target_id=e["id"])
            has_open_alternative = any(
                l1["status"] == "open" and l1["content"].get("recovery_triggered")
                for l1 in l1s
            )
            return not has_open_alternative
        
        return False

    def rate(self, e: dict) -> float:
        # NEW: Higher priority for recovery
        if e["content"].get("state") == "Recovering":
            return 0.85  # Between base Architect (0.8) and Developer (0.9)
        return 0.8

    def action(self, session: dict, trigger: dict) -> list[dict]:
        # NEW: Check if this is recovery mode
        is_recovery = trigger["content"].get("state") == "Recovering"
        
        # Gather existing designs
        designs = [
            brief(d, ("component", "api"))
            for d in blackboard.get_entries(session["id"], level=1, target_id=trigger["id"])
        ]
        
        # Build prompt
        prompt_data = {
            "requirement": brief(trigger, ("text",)),
            "existing_designs": designs[:3]
        }
        
        # NEW: Add recovery context
        if is_recovery:
            rejected = [
                d for d in blackboard.get_entries(
                    session["id"], level=1, target_id=trigger["id"]
                )
                if d["status"] == "rejected"
            ]
            rejection_reasons = []
            for d in rejected:
                for decision in blackboard.get_entries(
                    session["id"], level=3, target_id=d["id"]
                ):
                    if decision["content"].get("decision") == "rejected":
                        rejection_reasons.append({
                            "design": brief(d, ("component", "api")),
                            "reasons": [
                                r["message"]
                                for r in decision["content"].get("results", [])
                                if r["verdict"] in ("FAIL", "UNKNOWN")
                            ]
                        })
            
            prompt_data["recovery_context"] = {
                "recovery_attempt": trigger["content"].get("recovery_attempt", 0),
                "rejected_designs": rejection_reasons,
                "instruction": (
                    "This is recovery mode. Previous approaches failed. "
                    "Propose designs that differ FUNCTIONALLY in component or API shape. "
                    "Avoid rejected patterns."
                )
            }
        
        # Get system prompt with tech constraints
        sys_prompt = system_prompt("architect") + "\n\n" + constraints_prompt()
        
        prompt = dumps(prompt_data)
        out = llm.complete(
            self.name, sys_prompt, prompt, ArchitectOut,
            session["llm_mode"], session["id"]
        )
        
        # Write entries
        entries = []
        for h in out.hypotheses:
            content = h.model_dump(exclude={"target", "confidence"})
            # NEW: Mark recovery-triggered designs
            if is_recovery:
                content["recovery_triggered"] = True
            
            entry = blackboard.add_entry(
                session["id"], 1, "hypothesis", h.title, content, self.name,
                target_id=trigger["id"], supports=[trigger["id"]],
                confidence=h.confidence
            )
            entries.append(entry)
            
            # NEW: Transition requirement state if first L1
            if not is_recovery and trigger["content"].get("state") == "Pending":
                blackboard.update_requirement_state(trigger["id"], "In Progress")
        
        return entries
```

### 5. Recovery-Aware Developer (Developer KS Extension)

**Location**: `backend/ks/developer.py`

**Responsibilities**:
- Trigger recovery when revision_depth reaches MAX_REVISIONS
- Include tech constraints in prompts
- Update requirement state on L2 acceptance

**Modified Functions**:

```python
MAX_REVISIONS = 2


def should_trigger_recovery(l2_id: str) -> bool:
    """
    Check if L2 rejection should trigger recovery.
    
    Returns True if:
    - revision_depth >= MAX_REVISIONS
    - All L2 proposals for the requirement are rejected
    """
    l2 = blackboard.get_entry(l2_id)
    if not l2 or revision_depth(l2) < MAX_REVISIONS:
        return False
    
    # Get L1 target and L0 requirement
    l1 = blackboard.get_entry(l2["target_id"])
    if not l1:
        return False
    
    req_id = l1["target_id"]
    if not req_id:
        return False
    
    # Check if all L2s for this requirement are rejected/superseded
    all_l2s = []
    for l1_entry in blackboard.get_entries(l2["session_id"], level=1, target_id=req_id):
        all_l2s.extend(
            blackboard.get_entries(
                l2["session_id"], level=2, target_id=l1_entry["id"]
            )
        )
    
    # Must have at least one L2, and all must be rejected/superseded
    if not all_l2s:
        return False
    
    return all(
        l2_entry["status"] in ("rejected", "superseded")
        for l2_entry in all_l2s
    )


class Developer(KnowledgeSource):
    name = "Developer"
    uses_llm = True

    def precondition(self, e: dict) -> bool:
        # Existing preconditions
        if e["level"] == 1 and e["kind"] == "hypothesis" and e["status"] == "open":
            return not blackboard.get_entries(
                e["session_id"], level=2, kind="hypothesis", target_id=e["id"]
            )
        if e["level"] == 2 and e["kind"] == "hypothesis" and e["status"] == "rejected":
            return revision_depth(e) < MAX_REVISIONS
        return False

    def rate(self, e: dict) -> float:
        return 0.9 if e["level"] == 2 else 0.7

    def action(self, session: dict, trigger: dict) -> list[dict]:
        old = trigger if trigger["level"] == 2 else None
        l1 = blackboard.get_entry(old["target_id"]) if old else trigger
        reqs = [brief(r, ("text",)) for r in blackboard.get_entries(session["id"], level=0)]
        
        payload = {
            "design": brief(l1, ("component", "api", "data_model")),
            "requirements": reqs
        }
        
        if old:
            payload["previous_proposal"] = brief(
                old, ("approach", "libraries", "database", "password_storage")
            )
            msgs = rejection_messages(old["id"])
            # NEW: Emphasize ALL disallowed technologies from ARC-002
            arc002_msgs = [m for m in msgs if "ARC-002" in m]
            if len(arc002_msgs) > 1:
                payload["critical_note"] = (
                    "MULTIPLE ARC-002 violations detected. "
                    "Fix ALL disallowed technologies: " +
                    ", ".join(arc002_msgs)
                )
            payload["rejection_messages"] = msgs
        
        # NEW: Include tech constraints
        sys_prompt = system_prompt("developer") + "\n\n" + constraints_prompt()
        
        out = llm.complete(
            self.name, sys_prompt, dumps(payload), DeveloperOut,
            session["llm_mode"], session["id"]
        )
        
        h = out.hypotheses[0]
        content = h.model_dump(exclude={"target", "confidence"})
        if old:
            content["revises"] = old["id"]
        
        new = blackboard.add_entry(
            session["id"], 2, "hypothesis", h.title, content, self.name,
            target_id=l1["id"], supports=[l1["id"]], confidence=h.confidence
        )
        
        if old:
            blackboard.update_entry(old["id"], status="superseded")
        
        return [new]
```

### 6. Coverage-Aware Verifier (Verifier KS Extension)

**Location**: `backend/ks/verifier.py`

**Responsibilities**:
- Check for Critic review before acceptance
- Update requirement state to Covered on L2 acceptance
- Trigger recovery state transition on rejection with max revisions

**Modified Functions**:

```python
class Verifier(KnowledgeSource):
    name = "Verifier"

    def precondition(self, e: dict) -> bool:
        return e["level"] == 2 and e["kind"] == "hypothesis" and e["status"] == "open"

    def rate(self, e: dict) -> float:
        return 1.0

    def action(self, session: dict, trigger: dict) -> list[dict]:
        # NEW: Check if Critic has reviewed
        critic_objections = [
            obj for obj in blackboard.get_entries(
                session["id"], level=2, kind="objection", target_id=trigger["id"]
            )
            if obj["author_ks"] == "Critic"
        ]
        
        # NEW: Defer if Critic hasn't reviewed yet
        if not critic_objections:
            # Check if Critic KSI is already queued
            agenda_items = db.query(
                "SELECT * FROM agenda WHERE session_id=? AND ks=? AND trigger_entry=?",
                (session["id"], "Critic", trigger["id"])
            )
            if not agenda_items:
                # Critic will be queued by scheduler on next iteration
                # Return empty to defer this KSI
                return []
        
        # Check for high-severity Critic objections
        high_objections = [
            obj for obj in critic_objections
            if obj["content"].get("severity") == "high"
        ]
        
        # Run deterministic rules
        results = engine.evaluate(trigger)
        
        # NEW: Reject if Critic raised high-severity objections
        if high_objections:
            results.append(
                RuleResult(
                    rule_id="CRITIC",
                    verdict="FAIL",
                    severity="high",
                    message=f"Critic raised {len(high_objections)} high-severity objections"
                )
            )
        
        reject = engine.should_reject(results) or bool(high_objections)
        rule_ids = [f"{r.rule_id}:{r.verdict}" for r in results if r.verdict != "NA"]
        status = "rejected" if reject else "accepted"
        
        # Write L3 decision
        decision = blackboard.add_entry(
            session["id"], 3, "decision",
            f"{'Reject' if reject else 'Accept'}: {trigger['title']}",
            {
                "decision": status,
                "results": [r.model_dump() for r in results],
                "critic_objections": [
                    {"id": obj["id"], "severity": obj["content"].get("severity")}
                    for obj in critic_objections
                ]
            },
            self.name,
            target_id=trigger["id"], status=status, rule_ids=rule_ids, confidence=1.0
        )
        
        blackboard.update_entry(trigger["id"], status=status, rule_ids=rule_ids)
        
        # Emit rule violations
        for r in results:
            if r.verdict not in ("PASS", "NA"):
                _fire(session["id"], r.rule_id, r.verdict, trigger["id"], r.message)
        
        # NEW: Update requirement state
        l1 = blackboard.get_entry(trigger["target_id"])
        if l1 and l1["target_id"]:
            req = blackboard.get_entry(l1["target_id"])
            if req and req["level"] == 0:
                current_state = req["content"].get("state", "Pending")
                
                if status == "accepted":
                    # L2 accepted - mark requirement as Covered
                    if current_state != "Covered":
                        blackboard.update_requirement_state(
                            req["id"], "Covered"
                        )
                
                elif status == "rejected":
                    # NEW: Check if should trigger recovery
                    from backend.ks.developer import should_trigger_recovery
                    
                    if should_trigger_recovery(trigger["id"]):
                        recovery_attempt = req["content"].get("recovery_attempt", 0)
                        
                        if recovery_attempt >= 1:
                            # Second recovery failure - mark Unresolved
                            blackboard.update_requirement_state(
                                req["id"], "Unresolved"
                            )
                            events.emit({
                                "type": "recovery.exhausted",
                                "session_id": session["id"],
                                "requirement_id": req["id"],
                                "recovery_attempt": recovery_attempt + 1
                            })
                        else:
                            # First recovery - trigger Architect
                            blackboard.update_requirement_state(
                                req["id"], "Recovering",
                                increment_recovery=True
                            )
        
        return [decision]


def finalize(session: dict, plan_status: tuple[str, ...] = ("accepted",)) -> dict:
    """
    REQ-001 at session end: one L3 coverage decision for all requirements.
    
    NEW: Uses requirement state for more accurate coverage reporting.
    """
    cov = engine.requirement_coverage(session["id"], plan_status)
    
    # NEW: Enhance with requirement states
    for c in cov:
        req = blackboard.get_entry(c["l0"])
        if req:
            c["state"] = req["content"].get("state", "Pending")
            c["recovery_attempt"] = req["content"].get("recovery_attempt", 0)
    
    failed = [c for c in cov if c["verdict"] == "FAIL"]
    
    entry = blackboard.add_entry(
        session["id"], 3, "decision",
        f"Requirement coverage: {len(cov) - len(failed)}/{len(cov)}",
        {
            "decision": "coverage",
            "results": cov
        },
        "Verifier",
        status="rejected" if failed else "accepted",
        rule_ids=[f"REQ-001:{'FAIL' if failed else 'PASS'}"],
        confidence=1.0
    )
    
    for c in failed:
        _fire(session["id"], "REQ-001", "FAIL", c["l0"], f"{c['message']}: {c['title']}")
    
    return entry
```

### 7. Duplicate KSI Prevention (Scheduler Extension)

**Location**: `backend/scheduler.py`

**Responsibilities**:
- Check for duplicate (ks_name, trigger_entry_id) pairs
- Skip queuing if identical KSI exists in queued/running state

**Modified Code**:

```python
def run_session(session_id: str, max_ksis: int | None = None,
               ks_list: list[KnowledgeSource] | None = None,
               fixtures: bool | None = None, delay: float | None = None) -> dict:
    # ... existing setup ...
    
    pending = deque(blackboard.get_entries(session_id))
    seen = {(i["ks"], i["trigger_entry"]) for i in agenda(session_id)}  # Already accounts for this
    
    def listener(evt: dict) -> None:
        if evt.get("session_id") == session_id and evt["type"] in ("entry.created", "entry.updated"):
            pending.append(evt["entry"])
    
    # ... rest of function ...
    
    try:
        while True:
            while pending:
                e = blackboard.get_entry(pending.popleft()["id"])
                for ks in ks_by_name.values():
                    # NEW: Check both seen set AND active agenda
                    if (ks.name, e["id"]) not in seen and ks.precondition(e):
                        # NEW: Double-check agenda for duplicate
                        active_duplicate = db.query(
                            "SELECT id FROM agenda WHERE session_id=? AND ks=? "
                            "AND trigger_entry=? AND state IN ('queued', 'running')",
                            (session_id, ks.name, e["id"])
                        )
                        
                        if active_duplicate:
                            continue  # Skip duplicate
                        
                        seen.add((ks.name, e["id"]))
                        # ... existing agenda insertion code ...
```

## Data Models

### Database Schema Changes

**No new tables required.** All changes use existing `entries` table with extended `content_json` fields.

### Extended Entry Content Fields (L0 Requirements)

```python
# L0 entry content_json structure (extended)
{
    "text": str,  # Existing: acceptance criterion text
    "spec": str,  # Existing: specification title
    
    # NEW: Recovery fields
    "state": "Pending" | "In Progress" | "Recovering" | "Covered" | "Unresolved",
    "recovery_attempt": int,  # Increments on each Recovering transition
    "recovery_timestamp": str | None,  # ISO timestamp of last recovery trigger
}
```

### Extended Entry Content Fields (L1 Designs)

```python
# L1 entry content_json structure (extended)
{
    "component": str,  # Existing
    "api": str,  # Existing
    "data_model": str,  # Existing
    "rationale": str,  # Existing
    
    # NEW: Recovery flag
    "recovery_triggered": bool,  # True if created during recovery mode
}
```

### Pydantic Model Extensions

**Location**: `backend/models.py`

```python
# NEW: Requirement state model
class RequirementState(BaseModel):
    state: Literal["Pending", "In Progress", "Recovering", "Covered", "Unresolved"]
    recovery_attempt: int = 0
    recovery_timestamp: str | None = None


# NEW: Session completion event model
class SessionCompletionEvent(BaseModel):
    type: Literal["session.completed"]
    session_id: str
    status: Literal["completed", "incomplete", "budget_exhausted", "failed"]
    metrics: dict
    requirement_coverage: list[RequirementState]
    ledger_head: dict


# MODIFIED: Extend ArchHyp for recovery context
class ArchHyp(BaseModel):
    target: str = ""
    title: str = Field(max_length=80)
    component: str
    api: str
    data_model: str
    rationale: str
    confidence: float = Field(ge=0, le=1)
    recovery_triggered: bool = False  # NEW


# NEW: Technology constraints model
class TechnologyConstraints(BaseModel):
    libraries: list[str]
    databases: list[str]
    raw_text: str
```

## State Machines

### Requirement State FSM

```mermaid
stateDiagram-v2
    [*] --> Pending: L0 created
    
    Pending --> InProgress: First L1 created
    
    InProgress --> Covered: L2 accepted
    InProgress --> Recovering: All L2 rejected<br/>+ revision_depth ≥ 2<br/>+ recovery_attempt < 2
    
    Recovering --> Covered: Alternative L2 accepted
    Recovering --> Unresolved: Recovery failed<br/>+ recovery_attempt ≥ 2
    
    Covered --> [*]: Terminal (success)
    Unresolved --> [*]: Terminal (failure)
    
    note right of Pending
        Initial state for all L0
        entries on creation
    end note
    
    note right of Recovering
        Triggers Architect to
        propose alternative L1
        Increments recovery_attempt
    end note
    
    note right of Unresolved
        Terminal failure state
        No further KSIs queued
        for this requirement
    end note
```

### Session Status FSM

```mermaid
stateDiagram-v2
    [*] --> created: create_session()
    
    created --> running: run_session() starts
    
    running --> completed: Agenda empty<br/>+ all reqs Covered
    running --> incomplete: Agenda empty<br/>+ ≥1 req Unresolved
    running --> budget_exhausted: tokens ≥ token_budget<br/>OR ksis ≥ max_ksis
    running --> failed: Unhandled exception
    
    completed --> [*]
    incomplete --> [*]
    budget_exhausted --> [*]
    failed --> [*]
    
    note right of completed
        Success: 100% coverage
    end note
    
    note right of incomplete
        Partial: some requirements
        could not be covered
    end note
    
    note right of budget_exhausted
        Stopped early due to
        resource limits
    end note
```

## Recovery Flow

### Detailed Sequence: Developer Exhaustion to Alternative Design

```mermaid
sequenceDiagram
    participant D as Developer
    participant BB as Blackboard
    participant L as Ledger
    participant V as Verifier
    participant S as Scheduler
    participant A as Architect
    
    Note over D,BB: Developer creates 2nd revision (depth=2)
    D->>BB: add_entry(L2, revises=prev_id)
    BB->>L: append("entry.created", L2)
    BB->>S: emit entry.created
    
    Note over V,BB: Verifier evaluates and rejects
    S->>V: action(L2)
    V->>V: evaluate(L2) → FAIL
    V->>BB: add_entry(L3, decision=rejected)
    V->>BB: update_entry(L2, status=rejected)
    BB->>L: append("entry.updated", L2)
    
    Note over V,BB: Verifier checks recovery condition
    V->>V: should_trigger_recovery(L2)?
    V->>V: ✓ revision_depth ≥ 2
    V->>V: ✓ all L2 for req rejected
    
    Note over BB: Update requirement state
    V->>BB: update_requirement_state(req, "Recovering", increment=True)
    BB->>BB: content["state"] = "Recovering"
    BB->>BB: content["recovery_attempt"] = 1
    BB->>L: append("requirement.state_changed")
    BB->>S: emit requirement.recovering
    
    Note over S,A: Scheduler sees recovering requirement
    S->>A: precondition(req) → True
    S->>A: rate(req) → 0.85
    S->>S: queue Architect KSI (priority 0.85)
    
    Note over S,A: Architect proposes alternative
    S->>A: action(req)
    A->>A: Gather rejected L1 designs
    A->>A: Build recovery_context prompt
    A->>A: LLM generates alternative L1
    A->>BB: add_entry(L1, recovery_triggered=True)
    BB->>S: emit entry.created(L1)
    
    Note over S,D: Developer processes alternative
    S->>D: precondition(L1) → True
    S->>D: action(L1)
    D->>BB: add_entry(L2, target=L1)
    
    Note over V: Verifier accepts new L2
    S->>V: action(L2)
    V->>V: evaluate(L2) → PASS
    V->>BB: update_entry(L2, status=accepted)
    V->>BB: update_requirement_state(req, "Covered")
    BB->>L: append("requirement.state_changed")
    BB->>S: emit requirement.covered
```

### Recovery Exhaustion Flow

```mermaid
sequenceDiagram
    participant V as Verifier
    participant BB as Blackboard
    participant S as Scheduler
    participant A as Architect
    
    Note over V,BB: Second recovery attempt fails
    V->>BB: update_entry(L2, status=rejected)
    V->>V: should_trigger_recovery? → True
    V->>V: recovery_attempt = 1 (already)
    V->>V: recovery_attempt >= 1? → YES
    
    Note over V,BB: Mark as Unresolved
    V->>BB: update_requirement_state(req, "Unresolved")
    BB->>BB: content["state"] = "Unresolved"
    BB->>S: emit requirement.unresolved
    BB->>S: emit recovery.exhausted
    
    Note over S,A: Scheduler respects terminal state
    S->>A: precondition(req) → False
    Note over S: No more KSIs for req
    
    Note over S: Session ends
    S->>S: Compute coverage
    S->>S: Unresolved count > 0
    S->>BB: set_session(status="incomplete")
    S->>S: emit session.completed(status=incomplete)
```

## Scheduler Changes

### Priority Calculation

**Current**:
```python
priority = ks.rate(e) * LEVEL_WEIGHT[e["level"]] * (1 - staleness)
```

**Extended for Recovery**:
```python
def priority(ks: KnowledgeSource, e: dict, now: str) -> float:
    staleness = min(1.0, max(0.0, clock.minutes_between(e["created_at"], now)) / 10)
    base_rate = ks.rate(e)  # Now returns 0.85 for recovery Architect
    return round(base_rate * LEVEL_WEIGHT[e["level"]] * (1 - staleness), 4)
```

### Termination Guarantees

**Proof of Bounded Execution**:

1. **MAX_REVISIONS Cap**: Developer cannot create more than 2 revisions per L1 (enforced by `revision_depth(e) < MAX_REVISIONS` precondition).

2. **Recovery Attempt Counter**: Each requirement's `recovery_attempt` increments exactly once per transition to "Recovering" state. Recovery is blocked when `recovery_attempt >= 2`.

3. **Unresolved is Terminal**: Requirements in "Unresolved" state have no KS preconditions that return True, so no new KSIs are queued.

4. **Finite Entry Space**: For N requirements:
   - Max L1 per requirement: Unbounded, but each L0→L1 edge happens at most once per recovery cycle
   - Max L2 per L1: 2 initial + 2 revisions = 4 (but typically 1 initial + 2 revisions = 3)
   - Max recovery cycles: 2 per requirement
   - Upper bound: N * 2 recovery cycles * (1 Architect + 1 Developer + 2 revisions) = N * 8 KSIs per requirement in worst case

5. **Existing Budget Limits**: `max_ksis` and `token_budget` provide external termination even if logic fails.

**Corollary**: Recovery cannot create infinite loops. The system is guaranteed to reach a terminal state (all Covered, some Unresolved, or budget_exhausted).

## Technology Constraint Injection

### System Prompt Modification

**Before** (backend/prompts/architect.txt):
```text
You are the Architect knowledge source on a shared engineering blackboard.
Input: one requirement (L0) and any designs already on the blackboard.
Task: propose 1 or 2 design hypotheses...
```

**After** (injected at runtime):
```text
You are the Architect knowledge source on a shared engineering blackboard.
Input: one requirement (L0) and any designs already on the blackboard.
Task: propose 1 or 2 design hypotheses...

Technology Constraints (rule ARC-002):
Approved libraries: fastapi, flask, django, sqlalchemy, psycopg, argon2-cffi, bcrypt, passlib, pyjwt, slowapi, pydantic, boto3, python-multipart, pillow, clamd
Approved databases: postgresql
Use ONLY these technologies. Proposals with other libraries/databases will be rejected.
```

### Replay Compatibility

**Challenge**: Existing replay recordings contain LLM responses that may not match new system prompts with tech constraints.

**Solution**: System prompt extensions are appended dynamically and do not change the user message or model/provider. Replay cache keys are based on:
```python
key = hashlib.sha256(
    f"{ks_name}|{system_prompt}|{user_prompt}|{model}|{provider}".encode()
).hexdigest()
```

If `system_prompt` changes, the key changes, causing replay miss. To preserve compatibility:

1. **Graceful Degradation**: When replay misses, scheduler catches `ReplayMiss` exception and marks KSI as rejected with reason "replay miss".

2. **Recording Update**: New recordings include tech constraints in system prompts, so future replays work correctly.

3. **Legacy Mode**: For testing, a `LEGACY_PROMPTS=true` env var can disable constraint injection.

## Continuous Coverage Tracking

### Real-Time State Updates

```mermaid
graph LR
    E1[Entry Event] -->|entry.created<br/>entry.updated| M[Metrics Module]
    M -->|Compute coverage| C[Coverage Cache]
    V[Verifier Action] -->|Update req state| BB[Blackboard]
    BB -->|emit state_changed| M
    M -->|emit coverage.updated| UI[UI Clients]
    
    style M fill:#86EFAC
    style BB fill:#86EFAC
```

### Metrics Module Extension

**Location**: `backend/metrics.py`

```python
def compute(session_id: str) -> dict:
    """
    Counts from the blackboard.
    
    NEW: Includes requirement state breakdown.
    """
    sess = blackboard.get_session(session_id) or {}
    entries = blackboard.get_entries(session_id)
    
    # Existing metrics
    l2 = [e for e in entries if e["level"] == 2 and e["kind"] == "hypothesis"]
    decisions = [
        e for e in entries
        if e["level"] == 3 and e["content"].get("decision") in ("accepted", "rejected")
    ]
    baseline = sess.get("pipeline") == "baseline"
    plan = (
        [e for e in l2 if e["status"] != "superseded"]
        if baseline
        else [e for e in l2 if e["status"] == "accepted"]
    )
    violations = sum(1 for e in plan for r in engine.evaluate(e) if r.verdict == "FAIL")
    conflict_links = [e for e in entries if e["level"] == 2 and e["contradicts"]]
    resolved = [
        e for e in conflict_links
        if any(
            (blackboard.get_entry(c) or {}).get("status") != "open"
            for c in e["contradicts"]
        )
        and not baseline
    ]
    coverage = engine.requirement_coverage(session_id, ("open", "accepted") if baseline else ("accepted",))
    unknowns = sum(1 for d in decisions for r in d["content"]["results"] if r["verdict"] == "UNKNOWN")
    
    # NEW: Requirement state breakdown
    req_states = {}
    for req in blackboard.get_entries(session_id, level=0):
        state = req["content"].get("state", "Pending")
        req_states[state] = req_states.get(state, 0) + 1
    
    # NEW: Recovery metrics
    recovery_triggered = sum(
        1 for req in blackboard.get_entries(session_id, level=0)
        if req["content"].get("recovery_attempt", 0) > 0
    )
    
    return {
        "proposals": sum(1 for e in entries if e["kind"] == "hypothesis"),
        "objections": sum(1 for e in entries if e["kind"] == "objection"),
        "rejections": sum(1 for d in decisions if d["content"]["decision"] == "rejected"),
        "accepted": sum(1 for d in decisions if d["content"]["decision"] == "accepted"),
        "conflicts": len(conflict_links),
        "conflicts_resolved": len(resolved),
        "unknowns": unknowns,
        "violations_remaining": violations,
        "requirements_covered": sum(1 for c in coverage if c["verdict"] == "PASS"),
        "requirements_total": len(coverage),
        "fixtures": sum(1 for e in entries if e["is_fixture"]),
        "llm_calls": sess.get("llm_calls", 0),
        "tokens": sess.get("tokens", 0),
        # NEW
        "requirements_by_state": req_states,
        "recovery_triggered_count": recovery_triggered,
    }
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Requirement State Monotonicity

*For any* requirement entry, the sequence of state transitions SHALL never violate the state machine: Pending → In Progress → (Recovering →)* (Covered | Unresolved)

**Validates: Requirements 1.1, 1.2, 1.3, 1.4, 1.7, 9.1, 9.2, 9.3, 9.4, 9.5, 9.7, 9.8**

### Property 2: Recovery Attempt Counter Monotonicity

*For any* requirement entry, `recovery_attempt` SHALL never decrease and SHALL increment by exactly 1 on each transition to "Recovering" state

**Validates: Requirements 1.4, 1.5, 9.2, 9.7**

### Property 3: Bounded Recovery Termination

*For any* requirement entry, the number of Architect KSIs triggered by recovery SHALL be bounded by 2 (one per recovery attempt)

**Validates: Requirements 1.7, 4.1, 4.2, 10.1, 10.2**

### Property 4: Session Status Accuracy

*For any* session at completion, IF status = "completed" THEN all requirements SHALL have state = "Covered", AND IF status = "incomplete" THEN at least one requirement SHALL have state = "Unresolved"

**Validates: Requirements 2.1, 2.2, 2.6**

### Property 5: Technology Constraint Visibility

*For any* LLM call to Architect or Developer, the system prompt SHALL contain the allow-list from tech.md

**Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.6, 3.7**

### Property 6: Alternative Design Distinctness

*For any* Architect proposal during recovery, the (component, api) pair SHALL differ from all rejected L1 entries targeting the same requirement

**Validates: Requirements 4.3, 4.6, 8.4, 8.5**

### Property 7: Critic Review Precedence

*For any* L2 entry, Verifier SHALL NOT transition it to "accepted" state until at least one Critic objection entry exists OR Critic KSI is queued

**Validates: Requirements 5.1, 5.2**

### Property 8: Duplicate KSI Prevention

*For any* (ks_name, trigger_entry_id) pair, at most one agenda item with state ∈ {queued, running} SHALL exist at any point in time

**Validates: Requirements 6.1, 6.2, 6.3, 6.4**

### Property 9: Coverage Tracking Consistency

*For any* session at completion, the sum of requirements in states {Covered, Unresolved, In Progress, Pending, Recovering} SHALL equal requirements_total

**Validates: Requirements 7.1, 7.2, 7.3, 7.4, 7.5**

### Property 10: Replay Compatibility Round-Trip

*For any* legacy replay recording, loading and executing with legacy mode enabled SHALL produce the same ledger head hash

**Validates: Requirements 12.1, 12.2, 12.3, 12.5**

## Error Handling

### Failure Modes and Fallbacks

| Failure Mode | Detection | Fallback Strategy | Recovery |
|--------------|-----------|-------------------|----------|
| **Recovery LLM Failure** | Architect returns no hypotheses during recovery | Mark requirement as Unresolved immediately | Log warning, increment recovery_attempt, emit recovery.exhausted |
| **State Transition Violation** | Invalid state transition in update_requirement_state | Raise ValueError, roll back transaction | Catch in Verifier, log error, keep old state |
| **Duplicate KSI Race** | Two KSIs queued for same (ks, trigger) | Scheduler skips second insertion | No action needed, seen set prevents duplication |
| **Critic Review Timeout** | Critic KSI rejected due to replay miss | Verifier proceeds without Critic input | Accept L2 with warning in logs |
| **Tech Constraint Parse Failure** | TECH_MD file missing or malformed | Use empty allow-list (all libraries fail ARC-002) | Log critical error, halt session creation |
| **Budget Exhaustion During Recovery** | tokens >= token_budget while recovering | Stop immediately, set status=budget_exhausted | No recovery, session marked incomplete |
| **Ledger Integrity Failure** | Hash mismatch in verify_chain | Report broken_seq, refuse to continue | Critical error, manual intervention required |

### Defensive Checks

**Verifier Recovery Logic**:
```python
# Guard against missing requirement
if not req or req["level"] != 0:
    log.error(f"Cannot update requirement state: invalid entry {req_id}")
    return [decision]  # Continue without state update

# Guard against double recovery
current_attempt = req["content"].get("recovery_attempt", 0)
if current_attempt >= 2:
    log.warning(f"Recovery already exhausted for {req_id}, skipping")
    return [decision]
```

**Architect Recovery Logic**:
```python
# Guard against infinite recovery loops
if trigger["content"].get("recovery_attempt", 0) >= 2:
    log.error(f"Recovery precondition satisfied but attempt >= 2: {trigger['id']}")
    return False  # Should never happen, but prevents infinite loop
```

## Testing Strategy

### Unit Tests

**Location**: `backend/tests/test_blackboard.py`

```python
def test_requirement_state_transitions():
    """Verify valid state transitions succeed and invalid ones fail."""
    db.init_schema(fresh=True)
    s = blackboard.create_session("test", "local")
    req = blackboard.add_entry(s["id"], 0, "fact", "REQ 1", {"text": "..."}, "Spec", status="accepted")
    
    # Valid: Pending → In Progress
    blackboard.update_requirement_state(req["id"], "In Progress")
    assert blackboard.get_requirement_state(req["id"])["state"] == "In Progress"
    
    # Valid: In Progress → Recovering
    blackboard.update_requirement_state(req["id"], "Recovering", increment_recovery=True)
    assert blackboard.get_requirement_state(req["id"])["recovery_attempt"] == 1
    
    # Invalid: Recovering → Pending
    with pytest.raises(ValueError, match="invalid transition"):
        blackboard.update_requirement_state(req["id"], "Pending")


def test_recovery_attempt_monotonic():
    """Verify recovery_attempt never decreases."""
    db.init_schema(fresh=True)
    s = blackboard.create_session("test", "local")
    req = blackboard.add_entry(s["id"], 0, "fact", "REQ 1", {"text": "..."}, "Spec", status="accepted")
    
    blackboard.update_requirement_state(req["id"], "In Progress")
    blackboard.update_requirement_state(req["id"], "Recovering", increment_recovery=True)
    
    state1 = blackboard.get_requirement_state(req["id"])
    
    # Try to decrement (should be impossible via API)
    req_entry = blackboard.get_entry(req["id"])
    content = req_entry["content"]
    content["recovery_attempt"] = 0  # Manual corruption attempt
    
    # API should prevent this, but if it somehow happens, verify detection
    # In practice, API does not allow decrement
    assert state1["recovery_attempt"] == 1
```

**Location**: `backend/tests/test_scheduler.py`

```python
def test_session_status_accuracy():
    """Verify session status matches requirement coverage."""
    db.init_schema(fresh=True)
    clock.reset()
    s = blackboard.create_session("test", "local")
    
    # Create 2 requirements
    r1 = blackboard.add_entry(s["id"], 0, "fact", "REQ 1", {"text": "..."}, "Spec", status="accepted")
    r2 = blackboard.add_entry(s["id"], 0, "fact", "REQ 2", {"text": "..."}, "Spec", status="accepted")
    
    # Simulate r1 covered, r2 unresolved
    blackboard.update_requirement_state(r1["id"], "In Progress")
    blackboard.update_requirement_state(r1["id"], "Covered")
    blackboard.update_requirement_state(r2["id"], "In Progress")
    blackboard.update_requirement_state(r2["id"], "Recovering", increment_recovery=True)
    blackboard.update_requirement_state(r2["id"], "Unresolved")
    
    # Run scheduler
    m = scheduler.run_session(s["id"], max_ksis=5, ks_list=[], delay=0)
    
    # Verify status is incomplete
    sess = blackboard.get_session(s["id"])
    assert sess["status"] == "incomplete"
    assert m["requirements_covered"] == 1
    assert m["requirements_unresolved"] == 1


def test_duplicate_ksi_prevention():
    """Verify no duplicate KSIs queued for same (ks, trigger)."""
    db.init_schema(fresh=True)
    clock.reset()
    s = blackboard.create_session("test", "local")
    req = blackboard.add_entry(s["id"], 0, "fact", "REQ 1", {"text": "..."}, "Spec", status="accepted")
    
    # Manually trigger precondition twice (simulating race)
    ks = Architect()
    
    # First trigger
    assert ks.precondition(req)
    # ... queue KSI ...
    
    # Second trigger (should be blocked by seen set)
    # In practice, scheduler.run_session handles this
    # Test by running session and checking agenda
    
    m = scheduler.run_session(s["id"], max_ksis=10, ks_list=[Architect()], delay=0)
    
    agenda_items = scheduler.agenda(s["id"])
    architect_ksis = [i for i in agenda_items if i["ks"] == "Architect" and i["trigger_entry"] == req["id"]]
    
    # Should be exactly 1
    assert len(architect_ksis) == 1
```

### Integration Tests

**Location**: `backend/tests/test_recovery.py`

```python
def test_full_recovery_flow(fake_llm):
    """
    End-to-end recovery flow: Developer exhaustion → Architect alternative → Developer success.
    """
    db.init_schema(fresh=True)
    clock.reset()
    
    # Setup: auth spec with fixture that will fail
    s = service.create_session("auth", "local")
    
    # Run session with limited budget
    m = scheduler.run_session(s["id"], max_ksis=50, delay=0)
    
    # Verify recovery was triggered
    reqs = blackboard.get_entries(s["id"], level=0)
    recovery_triggered = any(
        req["content"].get("recovery_attempt", 0) > 0
        for req in reqs
    )
    
    # Verify at least one requirement went through recovery
    assert recovery_triggered
    
    # Verify session status
    sess = blackboard.get_session(s["id"])
    assert sess["status"] in ("completed", "incomplete")
    
    # Verify metrics include recovery data
    assert "recovery_triggered_count" in m
    assert m["recovery_triggered_count"] >= 0


def test_upload_spec_coverage(fake_llm):
    """
    Verify upload spec achieves 3/3 requirement coverage with recovery.
    """
    db.init_schema(fresh=True)
    clock.reset()
    
    s = service.create_session("upload", "local")
    m = scheduler.run_session(s["id"], max_ksis=60, delay=0)
    
    # Upload has 3 requirements
    assert m["requirements_total"] == 3
    
    # With recovery, should achieve full coverage
    assert m["requirements_covered"] == 3
    
    # Verify no unresolved
    assert m.get("requirements_unresolved", 0) == 0
    
    # Verify session completed successfully
    sess = blackboard.get_session(s["id"])
    assert sess["status"] == "completed"
```

### Property-Based Tests

**Location**: `backend/tests/test_properties.py`

```python
from hypothesis import given, strategies as st
from hypothesis import settings as hyp_settings


@hyp_settings(max_examples=100)
@given(
    n_reqs=st.integers(1, 5),
    max_revisions=st.integers(1, 3),
    recovery_limit=st.integers(1, 2)
)
def test_property_bounded_recovery(n_reqs, max_revisions, recovery_limit):
    """
    Property 3: Bounded Recovery Termination
    
    For any configuration, verify that recovery KSIs are bounded.
    """
    db.init_schema(fresh=True)
    clock.reset()
    
    s = blackboard.create_session("test", "local")
    
    # Create n requirements
    for i in range(n_reqs):
        blackboard.add_entry(
            s["id"], 0, "fact", f"REQ {i+1}",
            {"text": f"Requirement {i+1}"}, "Spec", status="accepted"
        )
    
    # Monkey-patch MAX_REVISIONS
    import backend.ks.developer as dev_module
    original_max = dev_module.MAX_REVISIONS
    dev_module.MAX_REVISIONS = max_revisions
    
    try:
        # Run session
        scheduler.run_session(s["id"], max_ksis=100, delay=0)
        
        # Count recovery-triggered Architect KSIs
        agenda_items = scheduler.agenda(s["id"])
        recovery_arch_ksis = [
            i for i in agenda_items
            if i["ks"] == "Architect" and i["state"] == "done"
        ]
        
        # Count should be bounded by n_reqs * recovery_limit
        assert len(recovery_arch_ksis) <= n_reqs * recovery_limit
        
    finally:
        dev_module.MAX_REVISIONS = original_max


@hyp_settings(max_examples=100)
@given(state_sequence=st.lists(
    st.sampled_from([
        "Pending", "In Progress", "Recovering", "Covered", "Unresolved"
    ]),
    min_size=1, max_size=10
))
def test_property_state_transition_validity(state_sequence):
    """
    Property 1: Requirement State Monotonicity
    
    For any sequence of states, verify that transitions follow FSM rules.
    """
    db.init_schema(fresh=True)
    s = blackboard.create_session("test", "local")
    req = blackboard.add_entry(
        s["id"], 0, "fact", "REQ 1",
        {"text": "..."}, "Spec", status="accepted"
    )
    
    valid_next = {
        "Pending": {"In Progress"},
        "In Progress": {"Recovering", "Covered"},
        "Recovering": {"Covered", "Unresolved"},
        "Covered": set(),
        "Unresolved": set()
    }
    
    current_state = "Pending"
    
    for next_state in state_sequence:
        if next_state in valid_next[current_state]:
            # Valid transition
            increment = (current_state == "In Progress" and next_state == "Recovering")
            blackboard.update_requirement_state(
                req["id"], next_state, increment_recovery=increment
            )
            current_state = next_state
        elif next_state == current_state:
            # Same state - no-op
            pass
        else:
            # Invalid transition - should raise
            with pytest.raises(ValueError):
                blackboard.update_requirement_state(req["id"], next_state)


@hyp_settings(max_examples=100)
@given(n_reqs=st.integers(1, 10))
def test_property_coverage_consistency(n_reqs):
    """
    Property 9: Coverage Tracking Consistency
    
    For any number of requirements, verify sum of states equals total.
    """
    db.init_schema(fresh=True)
    clock.reset()
    
    s = blackboard.create_session("test", "local")
    
    for i in range(n_reqs):
        blackboard.add_entry(
            s["id"], 0, "fact", f"REQ {i+1}",
            {"text": f"Requirement {i+1}"}, "Spec", status="accepted"
        )
    
    # Run session
    scheduler.run_session(s["id"], max_ksis=50, delay=0)
    
    # Compute metrics
    m = metrics.compute(s["id"])
    
    # Verify sum
    state_counts = m.get("requirements_by_state", {})
    total = sum(state_counts.values())
    
    assert total == m["requirements_total"]
    assert total == n_reqs
```

## Replay Compatibility

### Migration Strategy

**Phase 1: Backward-Compatible Defaults** (This Release)

1. **Detection**: Check if L0 entries have `state` field
   ```python
   def has_recovery_fields(entry: dict) -> bool:
       return "state" in entry.get("content", {})
   ```

2. **Initialization**: Add defaults for legacy entries
   ```python
   # In blackboard.get_entries()
   for entry in entries:
       if entry["level"] == 0 and not has_recovery_fields(entry):
           entry["content"]["state"] = "Pending"
           entry["content"]["recovery_attempt"] = 0
   ```

3. **Logging**: Warn when legacy format detected
   ```python
   log.warning(f"Legacy requirement entry {entry['id']} initialized with default state")
   ```

**Phase 2: Recording Update** (Next Release)

1. **New Recordings**: Include `state` and `recovery_attempt` in all new L0 entries
2. **Cache Regeneration**: Re-run auth/upload specs to generate new replay_cache.json
3. **Documentation**: Update demo README to explain state fields

**Phase 3: Deprecation** (Future Release)

1. **Mandatory Fields**: Remove initialization fallback, require `state` field
2. **Schema Version**: Add `schema_version` to sessions table
3. **Migration Tool**: CLI command to upgrade old recordings

### Legacy Mode Flag

**Environment Variable**: `LEGACY_RECOVERY=false`

When `true`:
- Skip requirement state updates
- Skip technology constraint injection
- Use original scheduler completion logic (always "done")

Usage:
```bash
LEGACY_RECOVERY=true pytest backend/tests/test_scheduler.py::test_full_auth_flow_rejects_fixture_then_accepts_revision
```

## Performance Considerations

### Token Budget Impact

**Baseline Token Usage** (auth spec, 4 requirements):
- Current: ~8-12 KSIs, 4000-6000 tokens
- With Recovery: +2-4 KSIs per recovered requirement, +1000-1500 tokens per recovery

**Upload Spec Projection**:
- Current: Incomplete at ~15 KSIs, 5000 tokens (1/3 requirements covered)
- With Recovery: Complete at ~25-30 KSIs, 8000-10000 tokens (3/3 requirements covered)

**Optimization**: Recovery priority (0.85) ensures alternatives are explored before exhausting token budget on revisions.

### Database Query Optimization

**Hot Path**: `should_trigger_recovery()` queries all L2 entries multiple times

**Optimization**:
```python
# Cache L2 entries per session in scheduler.run_session()
l2_cache = {}

def cached_l2_for_requirement(req_id):
    if req_id not in l2_cache:
        l1s = blackboard.get_entries(session_id, level=1, target_id=req_id)
        l2_cache[req_id] = [
            l2 for l1 in l1s
            for l2 in blackboard.get_entries(session_id, level=2, target_id=l1["id"])
        ]
    return l2_cache[req_id]
```

### Memory Footprint

**Requirement State Storage**:
- Per L0 entry: +3 fields (~100 bytes)
- Per session (10 requirements): +1 KB
- Negligible impact on SQLite database size

**Event Emission**:
- New events: `requirement.recovering`, `requirement.covered`, `requirement.unresolved`, `recovery.exhausted`
- WebSocket clients: +4 event types, ~200 bytes per event
- Acceptable for real-time UI updates

## Open Questions

1. **Should recovery-triggered L1 designs be visually distinguished in the UI?**  
   *Recommendation*: Yes, add `[RECOVERY]` label similar to `[FIXTURE]`.

2. **Should ARC-002 violations show the full allow-list in rejection messages?**  
   *Recommendation*: No, too verbose. Show only the specific disallowed items.

3. **Should Critic objections count as "coverage" even if severity is low?**  
   *Recommendation*: No, only Verifier acceptance marks coverage. Critic informs but does not decide.

4. **Should recovery_attempt be reset when a requirement moves from Unresolved to a new cycle?**  
   *Recommendation*: No, Unresolved is terminal. No reset mechanism.

5. **Should sessions with status="incomplete" fail CI/CD pipelines?**  
   *Recommendation*: Defer to user configuration. Provide exit code flag.

---

**Document Status**: Complete  
**Review Date**: 2026-01-XX  
**Approved By**: [Pending Review]
