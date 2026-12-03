# Implementation Plan: Requirement Recovery System

## Overview

This plan implements intelligent requirement recovery for the GRIMOIRE blackboard scheduler. The implementation adds bounded recovery mechanisms, accurate session completion states, and continuous requirement tracking while maintaining mathematical termination guarantees.

**Core Changes:**
- 5-state requirement FSM with explicit state tracking in entry content
- Bounded recovery via MAX_REVISIONS=2 and recovery_attempt counters
- Technology constraint injection into Architect/Developer system prompts
- Session completion status accuracy (completed/incomplete/budget_exhausted/failed)
- Duplicate KSI prevention and continuous coverage tracking

**Success Metrics:**
- Upload spec achieves 3/3 requirement coverage (currently 1/3)
- All 36 existing tests pass without modification
- 10 new property-based tests verify correctness properties
- Token budget remains under 12K tokens per session

## Tasks

### Phase 1: Foundation - Data Models and State Management

- [ ] 1. Extend Pydantic models for recovery fields
  - Add `RequirementState` model with state/recovery_attempt/recovery_timestamp fields
  - Add `SessionCompletionEvent` model with status/metrics/requirement_coverage
  - Extend `ArchHyp` model with `recovery_triggered: bool` field
  - Add `TechnologyConstraints` model with libraries/databases/raw_text
  - _Requirements: 1.1, 1.4, 1.5, 2.1, 2.6, 3.6, 3.7, 4.3_
  - _File: backend/models.py_

- [ ] 2. Implement requirement state management in Blackboard
  - [ ] 2.1 Add `update_requirement_state()` function
    - Validate state transitions using FSM rules
    - Increment recovery_attempt when increment_recovery=True
    - Record recovery_timestamp on Recovering transition
    - Update content_json via SQL UPDATE (not new entry)
    - Append ledger block for state_changed event
    - Emit requirement state change events
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 9.1, 9.2, 9.3, 9.4, 9.5_
    - _File: backend/blackboard.py_
  
  - [ ] 2.2 Add `get_requirement_state()` helper function
    - Return dict with state/recovery_attempt/recovery_timestamp
    - Handle missing fields with defaults for backward compatibility
    - _Requirements: 1.1, 1.4, 1.5, 12.2, 12.3_
    - _File: backend/blackboard.py_
  
  - [ ]* 2.3 Write unit tests for requirement state management
    - Test valid state transitions (Pending → In Progress → Recovering → Covered)
    - Test invalid state transitions raise ValueError
    - Test recovery_attempt increments correctly
    - Test recovery_timestamp is set on Recovering transition
    - Test terminal states (Covered, Unresolved) block further transitions
    - _Requirements: 9.1, 9.2, 9.3, 9.4, 9.5, 9.7, 9.8_
    - _File: backend/tests/test_blackboard.py_

- [ ] 3. Add technology constraint parsing to KS base module
  - [ ] 3.1 Implement `technology_constraints()` function
    - Parse tech.md using regex to extract library allow-list
    - Parse tech.md to extract approved databases
    - Cache results with @lru_cache
    - Return dict with libraries/databases/raw_text
    - Handle missing or malformed tech.md files
    - _Requirements: 3.6, 3.7_
    - _File: backend/ks/base.py_
  
  - [ ] 3.2 Implement `constraints_prompt()` helper
    - Format technology constraints for system prompt injection
    - Include ARC-002 rule reference
    - Return formatted string ready to append to system prompts
    - _Requirements: 3.1, 3.2, 3.3, 3.4_
    - _File: backend/ks/base.py_
  
  - [ ]* 3.3 Write unit tests for constraint parsing
    - Test parsing valid tech.md returns correct libraries and databases
    - Test malformed tech.md returns empty lists
    - Test constraints_prompt() format matches expected output
    - _Requirements: 3.6, 3.7_
    - _File: backend/tests/test_ks_base.py_

- [ ] 4. Checkpoint - Verify foundation layer
  - Ensure all tests pass: pytest -q backend/tests/test_blackboard.py backend/tests/test_ks_base.py
  - Verify state transitions work correctly
  - Verify technology constraints are parsed
  - Ask user if questions arise

### Phase 2: Recovery Mechanism - Architect and Developer

- [ ] 5. Extend Architect KS for recovery mode
  - [ ] 5.1 Add recovery precondition check
    - Detect L0 entries with state="Recovering"
    - Check no open L1 alternatives exist yet (avoid duplicate KSIs)
    - Return True to trigger recovery Architect KSI
    - _Requirements: 4.1, 4.2, 6.1, 6.2, 6.3_
    - _File: backend/ks/architect.py_
  
  - [ ] 5.2 Implement recovery priority boost
    - Return 0.85 priority for recovering requirements (between 0.8 and 0.9)
    - Return 0.8 priority for normal requirements
    - _Requirements: 4.1, 10.5_
    - _File: backend/ks/architect.py_
  
  - [ ] 5.3 Build recovery context in action()
    - Gather rejected L1 designs for the requirement
    - Extract rejection reasons from L3 decisions
    - Build recovery_context dict with recovery_attempt/rejected_designs/instruction
    - Add directive to propose functionally different designs
    - _Requirements: 4.2, 4.6, 8.1, 8.2, 8.3, 8.4, 8.5, 8.6_
    - _File: backend/ks/architect.py_
  
  - [ ] 5.4 Inject technology constraints into system prompt
    - Append constraints_prompt() to system_prompt("architect")
    - Apply to both initial and recovery prompts
    - _Requirements: 3.1, 3.2_
    - _File: backend/ks/architect.py_
  
  - [ ] 5.5 Mark recovery-triggered L1 entries
    - Set content["recovery_triggered"] = True for recovery designs
    - Transition requirement state from Pending to In Progress on first L1
    - _Requirements: 1.2, 4.3_
    - _File: backend/ks/architect.py_
  
  - [ ]* 5.6 Write unit tests for Architect recovery
    - Test recovery precondition detects Recovering state
    - Test recovery priority is 0.85
    - Test recovery_context is built correctly
    - Test recovery_triggered flag is set
    - Test technology constraints appear in system prompt
    - _Requirements: 4.1, 4.2, 4.3, 8.1, 8.2, 8.3_
    - _File: backend/tests/test_architect.py_

- [ ] 6. Extend Developer KS for recovery triggering
  - [ ] 6.1 Implement `should_trigger_recovery()` helper
    - Check revision_depth >= MAX_REVISIONS
    - Verify all L2 proposals for requirement are rejected/superseded
    - Return True when recovery should be triggered
    - _Requirements: 1.4, 4.1_
    - _File: backend/ks/developer.py_
  
  - [ ] 6.2 Enhance rejection message processing
    - Detect multiple ARC-002 violations in rejection_messages
    - Build critical_note emphasizing ALL disallowed technologies
    - Add critical_note to payload for LLM prompt
    - _Requirements: 3.5_
    - _File: backend/ks/developer.py_
  
  - [ ] 6.3 Inject technology constraints into system prompt
    - Append constraints_prompt() to system_prompt("developer")
    - Apply to both initial and revision prompts
    - _Requirements: 3.3, 3.4_
    - _File: backend/ks/developer.py_
  
  - [ ]* 6.4 Write unit tests for Developer recovery
    - Test should_trigger_recovery() detects exhaustion correctly
    - Test multiple ARC-002 violations are emphasized
    - Test technology constraints appear in system prompt
    - _Requirements: 1.4, 3.3, 3.4, 3.5, 4.1_
    - _File: backend/tests/test_developer.py_

- [ ] 7. Checkpoint - Verify recovery mechanism
  - Ensure all tests pass: pytest -q backend/tests/test_architect.py backend/tests/test_developer.py
  - Verify Architect detects recovery requirements
  - Verify Developer triggers recovery correctly
  - Ask user if questions arise

### Phase 3: Integration - Scheduler and Verifier

- [ ] 8. Extend Verifier KS for coverage-aware decisions
  - [ ] 8.1 Add Critic review check before acceptance
    - Query for Critic objections targeting the L2 entry
    - Defer acceptance if no Critic objections exist yet
    - Check if Critic KSI is already queued
    - Return empty list to defer if Critic not reviewed
    - _Requirements: 5.1, 5.2_
    - _File: backend/ks/verifier.py_
  
  - [ ] 8.2 Implement Critic objection processing
    - Detect high-severity Critic objections
    - Add CRITIC FAIL rule result if high-severity objections exist
    - Include critic_objections in L3 decision content
    - _Requirements: 5.3, 5.4, 5.5, 5.6_
    - _File: backend/ks/verifier.py_
  
  - [ ] 8.3 Add requirement state updates on L2 acceptance
    - Get L1 target and L0 requirement from L2 entry
    - Update requirement state to Covered when L2 accepted
    - Skip update if requirement already Covered
    - _Requirements: 1.3, 7.1, 7.2_
    - _File: backend/ks/verifier.py_
  
  - [ ] 8.4 Implement recovery triggering on L2 rejection
    - Call should_trigger_recovery() after rejection
    - Check recovery_attempt to determine next state
    - Update to Unresolved if recovery_attempt >= 1 (second failure)
    - Update to Recovering with increment_recovery=True if first failure
    - Emit recovery.exhausted event when moving to Unresolved
    - _Requirements: 1.4, 1.6, 1.7, 4.1, 4.5, 11.3, 11.4_
    - _File: backend/ks/verifier.py_
  
  - [ ] 8.5 Enhance finalize() with requirement states
    - Add state/recovery_attempt fields to coverage results
    - Include requirement state breakdown in L3 coverage decision
    - _Requirements: 2.7, 7.4, 7.5_
    - _File: backend/ks/verifier.py_
  
  - [ ]* 8.6 Write unit tests for Verifier integration
    - Test Critic review deferral logic
    - Test high-severity objections cause rejection
    - Test requirement state updates on acceptance
    - Test recovery triggering on rejection
    - Test finalize() includes state information
    - _Requirements: 5.1, 5.2, 5.3, 1.3, 1.4, 1.6, 1.7_
    - _File: backend/tests/test_verifier.py_

- [ ] 9. Extend Scheduler for accurate session completion
  - [ ] 9.1 Implement duplicate KSI prevention
    - Query agenda for active duplicate (ks, trigger_entry) with state IN ('queued', 'running')
    - Skip queuing if active duplicate found
    - Maintain seen set for fast path
    - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5_
    - _File: backend/scheduler.py_
  
  - [ ] 9.2 Add requirement coverage computation at session end
    - Query all L0 entries and get their states
    - Count requirements by state (Covered, Unresolved, etc.)
    - Compute unresolved_count and covered_count
    - _Requirements: 2.1, 2.2, 2.7, 7.3, 7.4, 7.5_
    - _File: backend/scheduler.py_
  
  - [ ] 9.3 Implement accurate session status determination
    - Set status="completed" if all requirements Covered
    - Set status="incomplete" if any requirement Unresolved or not Covered
    - Set status="budget_exhausted" if stopped due to tokens/max_ksis
    - Set status="failed" on unhandled exception
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5_
    - _File: backend/scheduler.py_
  
  - [ ] 9.4 Emit session.completed event with coverage details
    - Include final_status in event payload
    - Include requirement_coverage with states
    - Include requirements_covered/unresolved/total in metrics
    - Replace session.done with session.completed
    - _Requirements: 2.6, 2.7, 11.1, 11.2, 11.3, 11.4, 11.5_
    - _File: backend/scheduler.py_
  
  - [ ]* 9.5 Write unit tests for scheduler integration
    - Test duplicate KSI prevention logic
    - Test session status accuracy (completed vs incomplete)
    - Test coverage computation at session end
    - Test session.completed event structure
    - _Requirements: 6.1, 6.2, 6.3, 2.1, 2.2, 2.6_
    - _File: backend/tests/test_scheduler.py_

- [ ] 10. Extend Metrics module for recovery statistics
  - [ ] 10.1 Add requirement state breakdown to compute()
    - Count requirements by state (Pending, In Progress, Recovering, Covered, Unresolved)
    - Add requirements_by_state dict to metrics
    - Add recovery_triggered_count to metrics
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5_
    - _File: backend/metrics.py_
  
  - [ ]* 10.2 Write unit tests for metrics extension
    - Test requirements_by_state is computed correctly
    - Test recovery_triggered_count matches expectations
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5_
    - _File: backend/tests/test_metrics.py_

- [ ] 11. Checkpoint - Verify integration layer
  - Ensure all tests pass: pytest -q backend/tests/test_verifier.py backend/tests/test_scheduler.py backend/tests/test_metrics.py
  - Verify session completion status is accurate
  - Verify requirement coverage is tracked
  - Ask user if questions arise

### Phase 4: Testing and Validation

- [ ] 12. Write integration tests for end-to-end recovery flow
  - [ ] 12.1 Test full recovery flow (Developer exhaustion → Architect alternative)
    - Create session with fixture that will fail
    - Run session and verify recovery was triggered
    - Verify at least one requirement went through Recovering state
    - Verify session status is accurate (completed or incomplete)
    - Verify metrics include recovery_triggered_count
    - _Requirements: 1.4, 1.6, 4.1, 4.2, 4.3, 4.4, 4.5_
    - _File: backend/tests/test_recovery.py_
  
  - [ ] 12.2 Test upload spec achieves full coverage with recovery
    - Create upload session
    - Run session with max_ksis=60
    - Verify requirements_total=3
    - Verify requirements_covered=3 (up from 1/3 baseline)
    - Verify unresolved_count=0
    - Verify session status="completed"
    - _Requirements: 2.1, 2.2, 7.4, 7.5_
    - _File: backend/tests/test_recovery.py_
  
  - [ ] 12.3 Test recovery exhaustion flow
    - Create scenario where recovery fails twice
    - Verify requirement moves to Unresolved state
    - Verify no further KSIs queued for that requirement
    - Verify session status="incomplete"
    - Verify recovery.exhausted event is emitted
    - _Requirements: 1.7, 1.8, 2.2, 11.4_
    - _File: backend/tests/test_recovery.py_

- [ ] 13. Write property-based tests for correctness properties
  - [ ]* 13.1 Property 1: Requirement State Monotonicity
    - Generate arbitrary state sequences
    - Verify transitions follow FSM rules
    - Verify invalid transitions raise ValueError
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.7, 9.1, 9.2, 9.3, 9.4, 9.5, 9.7, 9.8_
    - _File: backend/tests/test_properties.py_
  
  - [ ]* 13.2 Property 2: Recovery Attempt Counter Monotonicity
    - Generate arbitrary event sequences
    - Verify recovery_attempt never decreases
    - Verify recovery_attempt increments exactly once per Recovering transition
    - _Requirements: 1.4, 1.5, 9.2, 9.7_
    - _File: backend/tests/test_properties.py_
  
  - [ ]* 13.3 Property 3: Bounded Recovery Termination
    - Generate arbitrary configurations (n_reqs, max_revisions, recovery_limit)
    - Run session and count recovery-triggered Architect KSIs
    - Verify count is bounded by n_reqs * recovery_limit
    - _Requirements: 1.7, 4.1, 4.2, 10.1, 10.2_
    - _File: backend/tests/test_properties.py_
  
  - [ ]* 13.4 Property 4: Session Status Accuracy
    - Generate sessions with varying requirement states
    - Verify status="completed" implies all Covered
    - Verify status="incomplete" implies at least one Unresolved
    - _Requirements: 2.1, 2.2, 2.6_
    - _File: backend/tests/test_properties.py_
  
  - [ ]* 13.5 Property 9: Coverage Tracking Consistency
    - Generate arbitrary number of requirements
    - Run session and compute metrics
    - Verify sum of state counts equals requirements_total
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5_
    - _File: backend/tests/test_properties.py_

- [ ] 14. Add replay compatibility tests
  - [ ] 14.1 Test legacy requirement initialization
    - Load session with requirements missing state fields
    - Verify default state="Pending" is set
    - Verify default recovery_attempt=0 is set
    - Verify warning is logged
    - _Requirements: 12.1, 12.2, 12.3, 12.4_
    - _File: backend/tests/test_replay_compat.py_
  
  - [ ] 14.2 Test new recordings include recovery fields
    - Create new session and run to completion
    - Verify L0 entries have state field in content
    - Verify L0 entries have recovery_attempt field
    - _Requirements: 12.5_
    - _File: backend/tests/test_replay_compat.py_

- [ ] 15. Run regression test suite
  - Run all existing tests: pytest -q backend/tests
  - Verify all 36 existing tests pass without modification
  - Fix any broken tests caused by new events or schema changes
  - _Requirements: All (non-breaking changes required)_

- [ ] 16. Checkpoint - Verify all tests pass
  - Ensure full test suite passes: pytest -q backend/tests
  - Verify upload spec achieves 3/3 coverage
  - Verify auth spec still passes with recovery enabled
  - Ask user if questions arise

### Phase 5: Documentation and Polish

- [ ] 17. Update PROGRESS.md
  - Add entry for requirement-recovery feature completion
  - Document coverage improvements (upload: 1/3 → 3/3)
  - Document new session completion states
  - _Requirements: All_

- [ ] 18. Add inline documentation
  - Add docstrings to update_requirement_state()
  - Add docstrings to should_trigger_recovery()
  - Add docstrings to technology_constraints()
  - Add inline comments explaining state transition logic
  - _Requirements: All_

- [ ] 19. Final validation
  - Run auth spec: python backend/cli.py run auth --mode replay
  - Run upload spec: python backend/cli.py run upload --mode replay
  - Verify metrics show accurate coverage
  - Verify session completion events are emitted
  - Verify ledger integrity maintained

## Notes

### Implementation Strategy

**Incremental Approach**: Each task builds on previous tasks, allowing for continuous validation through checkpoints.

**Testing Philosophy**:
- Unit tests validate individual functions in isolation
- Integration tests validate cross-component interactions
- Property-based tests validate correctness properties across all execution paths
- Regression tests ensure backward compatibility

**Backward Compatibility**:
- Legacy requirements without state fields are initialized with defaults
- Existing replay recordings continue to work (may show replay miss on new prompts)
- All existing tests pass without modification

**Performance Considerations**:
- Technology constraint parsing is cached with @lru_cache
- Duplicate KSI prevention uses fast seen set before SQL query
- State updates use content_json UPDATE, not new entry creation

### Task Dependencies

**Foundation Phase**: Tasks 1-4 are independent and can be parallelized
**Recovery Phase**: Tasks 5-7 depend on Phase 1 completion
**Integration Phase**: Tasks 8-11 depend on Phases 1 and 2 completion
**Testing Phase**: Tasks 12-16 depend on all implementation phases
**Documentation Phase**: Tasks 17-19 depend on testing completion

### Verification Strategy

**Checkpoints**: After each phase, run pytest on relevant test files to catch regressions early

**Coverage Target**: Upload spec must achieve 3/3 requirement coverage (from baseline 1/3)

**Token Budget**: Recovery should add ~2-4 KSIs per recovered requirement, staying under 12K tokens per session

**Termination Guarantee**: Mathematical proof relies on:
- MAX_REVISIONS=2 cap on revisions
- recovery_attempt >= 2 blocks further recovery
- Unresolved state is terminal (no KS preconditions match)

### Optional Tasks Marked with *

Tasks marked with `*` are optional property-based tests and can be skipped for faster MVP. However, they provide strong correctness guarantees and are recommended for production quality.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1", "3.1"] },
    { "id": 1, "tasks": ["2.1", "3.2"] },
    { "id": 2, "tasks": ["2.2", "2.3", "3.3"] },
    { "id": 3, "tasks": ["4"] },
    { "id": 4, "tasks": ["5.1", "5.2", "6.1"] },
    { "id": 5, "tasks": ["5.3", "5.4", "6.2", "6.3"] },
    { "id": 6, "tasks": ["5.5", "5.6", "6.4"] },
    { "id": 7, "tasks": ["7"] },
    { "id": 8, "tasks": ["8.1", "8.2", "9.1", "10.1"] },
    { "id": 9, "tasks": ["8.3", "8.4", "9.2"] },
    { "id": 10, "tasks": ["8.5", "8.6", "9.3", "10.2"] },
    { "id": 11, "tasks": ["9.4", "9.5"] },
    { "id": 12, "tasks": ["11"] },
    { "id": 13, "tasks": ["12.1", "14.1"] },
    { "id": 14, "tasks": ["12.2", "12.3", "14.2"] },
    { "id": 15, "tasks": ["13.1", "13.2", "13.3", "13.4", "13.5"] },
    { "id": 16, "tasks": ["15"] },
    { "id": 17, "tasks": ["16"] },
    { "id": 18, "tasks": ["17", "18"] },
    { "id": 19, "tasks": ["19"] }
  ]
}
```
