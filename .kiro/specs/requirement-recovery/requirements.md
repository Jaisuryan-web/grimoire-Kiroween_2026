# Requirements Document

## Introduction

This feature adds intelligent requirement recovery to the GRIMOIRE blackboard scheduler. Currently, sessions complete with status "done" even when requirements remain uncovered, and Developer revision exhaustion provides no architectural fallback. This feature introduces bounded recovery mechanisms, explicit requirement tracking, accurate session completion states, and technology constraint visibility to increase requirement coverage while preventing infinite loops.

## Glossary

- **Scheduler**: The focus-of-control component that manages the agenda and executes KSIs
- **Blackboard**: The shared workspace containing entries at L0 (requirements), L1 (design), L2 (implementation), L3 (decisions)
- **KS**: Knowledge Source (Architect, Developer, Critic, Verifier)
- **KSI**: Knowledge Source Instantiation queued on the agenda
- **Session**: A single execution run processing one specification
- **Requirement**: An L0 entry representing acceptance criteria
- **Coverage**: The state where a requirement has at least one accepted L2 implementation proposal
- **Recovery_Attempt**: A counter tracking how many times recovery has been triggered for a specific requirement
- **Technology_Constraint**: Libraries and databases approved in tech.md enforced by rule ARC-002
- **Alternative_Design**: An L1 hypothesis that differs functionally in component or API from prior L1 entries for the same requirement
- **Revision_Depth**: The count of L2 entries connected through the "revises" relationship chain

## Requirements

### Requirement 1: Track Requirement State Explicitly

**User Story:** As a scheduler, I want to track requirement states explicitly, so that I can determine when recovery is needed and when to stop.

#### Acceptance Criteria

1. WHEN a requirement entry is created, THE Blackboard SHALL initialize it with recovery_attempt=0 and state="Pending"
2. WHEN an L1 hypothesis targeting a requirement is created, THE Blackboard SHALL transition the requirement state to "In Progress"
3. WHEN an L2 proposal for a requirement is accepted by Verifier, THE Blackboard SHALL transition the requirement state to "Covered"
4. WHEN all L2 proposals for a requirement are rejected and revision_depth >= 2, THE Blackboard SHALL transition the requirement state to "Recovering" and increment recovery_attempt
5. WHEN recovery is triggered, THE Blackboard SHALL record the recovery timestamp in the requirement content
6. WHEN a requirement transitions to "Recovering", THE Blackboard SHALL emit a "requirement.recovery_triggered" event
7. WHEN recovery_attempt >= 2, THE Blackboard SHALL transition the requirement state to "Unresolved" instead of "Recovering"
8. WHEN a requirement is in state "Unresolved", THE Scheduler SHALL not queue further KSIs targeting that requirement

### Requirement 2: Provide Accurate Session Completion States

**User Story:** As a user, I want accurate session completion states, so that I can distinguish successful completion from incomplete coverage.

#### Acceptance Criteria

1. WHEN the agenda is exhausted and all requirements have state "Covered", THE Scheduler SHALL set session status to "completed"
2. WHEN the agenda is exhausted and at least one requirement has state "Unresolved", THE Scheduler SHALL set session status to "incomplete"
3. WHEN the token budget is exceeded before the agenda is exhausted, THE Scheduler SHALL set session status to "budget_exhausted"
4. WHEN the max_ksis limit is reached before the agenda is exhausted, THE Scheduler SHALL set session status to "budget_exhausted"
5. WHEN an unhandled exception occurs during KSI execution, THE Scheduler SHALL set session status to "failed"
6. WHEN the session status transitions to a terminal state, THE Scheduler SHALL emit a "session.completed" event with the final status and metrics
7. THE Scheduler SHALL include requirement coverage details in the session completion event payload

### Requirement 3: Expose Technology Constraints to LLM Agents

**User Story:** As an Architect or Developer, I want to see approved libraries and databases from tech.md, so that I can avoid ARC-002 violations.

#### Acceptance Criteria

1. WHEN Architect generates a prompt, THE Architect SHALL include the allow-list of libraries from tech.md in the system prompt
2. WHEN Architect generates a prompt, THE Architect SHALL include the approved databases from tech.md in the system prompt
3. WHEN Developer generates a prompt for initial L2 creation, THE Developer SHALL include technology constraints in the system prompt
4. WHEN Developer generates a prompt for L2 revision, THE Developer SHALL include technology constraints in the system prompt
5. WHEN ARC-002 reports multiple violations, THE Developer SHALL emphasize ALL disallowed technologies in the rejection message, not just the first one
6. THE System SHALL parse tech.md at KS initialization time to extract the library allow-list
7. THE System SHALL parse tech.md at KS initialization time to extract approved databases

### Requirement 4: Implement Architectural Fallback After Developer Exhaustion

**User Story:** As a scheduler, I want to trigger Architect to propose alternative designs when Developer revisions fail, so that uncovered requirements have a second chance.

#### Acceptance Criteria

1. WHEN a requirement transitions to "Recovering" state, THE Scheduler SHALL queue an Architect KSI targeting that requirement
2. WHEN Architect is triggered by recovery, THE Architect SHALL propose at least one alternative L1 design hypothesis
3. WHEN Architect proposes an alternative design during recovery, THE Blackboard SHALL mark the alternative with recovery_triggered=True in content
4. WHEN an alternative design is accepted, THE Scheduler SHALL queue a Developer KSI targeting the new L1
5. WHEN the alternative L1 is rejected, THE Scheduler SHALL transition the requirement state to "Unresolved" if recovery_attempt >= 2
6. THE Architect SHALL not propose designs identical in component and API to already-rejected designs for that requirement

### Requirement 5: Integrate Critic Review Before Acceptance

**User Story:** As a verifier, I want Critic to review proposals before final acceptance, so that design conflicts are detected early.

#### Acceptance Criteria

1. WHEN Verifier evaluates an L2 proposal, THE Verifier SHALL check if Critic has reviewed it
2. WHEN Critic has not yet reviewed an L2 proposal, THE Verifier SHALL defer acceptance and queue a Critic KSI
3. WHEN Critic raises objections with severity "high", THE Verifier SHALL reject the L2 proposal
4. WHEN Critic raises objections with severity "medium" or "low", THE Verifier SHALL accept the L2 proposal with warnings
5. WHEN Critic reports no objections, THE Verifier SHALL proceed with rule-based verification
6. THE Verifier SHALL record Critic objections in the L3 decision entry content

### Requirement 6: Prevent Duplicate Agenda Entries

**User Story:** As a scheduler, I want to prevent duplicate KSIs from being queued, so that the same work is not repeated unnecessarily.

#### Acceptance Criteria

1. WHEN a KSI precondition is satisfied, THE Scheduler SHALL check if an identical KSI already exists on the agenda
2. WHEN an identical KSI is found with state "queued", THE Scheduler SHALL not create a duplicate entry
3. WHEN an identical KSI is found with state "running", THE Scheduler SHALL not create a duplicate entry
4. THE Scheduler SHALL define identical KSIs as having the same (ks_name, trigger_entry_id) pair
5. WHEN a KSI completes with state "done", THE Scheduler SHALL allow new KSIs with the same (ks_name, trigger_entry_id) if preconditions change

### Requirement 7: Maintain Coverage Tracking Throughout Execution

**User Story:** As a metrics calculator, I want to track requirement coverage continuously, so that recovery decisions are based on current state.

#### Acceptance Criteria

1. WHEN an L2 proposal is accepted, THE Metrics Module SHALL update coverage counts immediately
2. WHEN an L2 proposal is rejected, THE Metrics Module SHALL recalculate coverage for the affected requirement
3. WHEN requirement state transitions occur, THE Metrics Module SHALL emit a "coverage.updated" event
4. THE Metrics Module SHALL compute coverage as the count of requirements with at least one accepted L2 reachable through an accepted or open L1
5. WHEN finalize() is called at session end, THE Metrics Module SHALL verify coverage consistency with requirement states

### Requirement 8: Parse and Format Alternative Design Prompts

**User Story:** As an Architect, I want recovery-triggered prompts to differ from initial prompts, so that I can propose genuinely different designs.

#### Acceptance Criteria

1. WHEN Architect is triggered by recovery, THE Architect SHALL receive the requirement with state "Recovering" in the prompt
2. WHEN Architect is triggered by recovery, THE Architect SHALL receive a list of all rejected L1 designs for that requirement
3. WHEN Architect is triggered by recovery, THE Architect SHALL receive rejection reasons from L3 decisions
4. THE Architect SHALL include a directive in the recovery prompt to propose designs that differ functionally in component or API
5. WHEN Architect receives rejected designs, THE Architect SHALL exclude designs where the component and API match any rejected design
6. THE Architect SHALL format recovery prompts with a "recovery_context" section distinct from initial prompts

### Requirement 9: Validate Recovery State Transitions

**User Story:** As a verifier, I want to validate recovery state transitions, so that invalid states are detected during testing.

#### Acceptance Criteria

1. THE System SHALL enforce that only requirements in state "In Progress" can transition to "Recovering"
2. THE System SHALL enforce that recovery_attempt increments exactly once per transition to "Recovering"
3. THE System SHALL enforce that requirements in state "Covered" cannot transition to "Recovering"
4. THE System SHALL enforce that requirements in state "Unresolved" remain terminal
5. THE System SHALL log a warning if a state transition violates the allowed state machine
6. THE Property_Test SHALL generate 100 or more test cases verifying state transitions for all state combinations
7. THE Property_Test SHALL verify that for any sequence of events, recovery_attempt never decreases
8. THE Property_Test SHALL verify that state sequences always match the pattern: Pending → In Progress → (Recovering →)* (Covered | Unresolved)

### Requirement 10: Preserve Execution and Token Budgets

**User Story:** As a scheduler, I want recovery mechanisms to respect existing budgets, so that sessions do not run indefinitely.

#### Acceptance Criteria

1. WHEN recovery KSIs are queued, THE Scheduler SHALL decrement remaining max_ksis count
2. WHEN recovery KSIs execute, THE Scheduler SHALL track token usage normally
3. WHEN token budget is exceeded during recovery, THE Scheduler SHALL stop and set status to "budget_exhausted"
4. WHEN max_ksis is exceeded during recovery, THE Scheduler SHALL stop and set status to "budget_exhausted"
5. THE Scheduler SHALL prioritize recovery KSIs with priority = 0.85 (between Architect base 0.8 and Developer base 0.9)

### Requirement 11: Emit Recovery Events for Observability

**User Story:** As a user, I want to observe recovery actions in real-time, so that I can understand why sessions take longer or fail.

#### Acceptance Criteria

1. WHEN a requirement transitions to "Recovering", THE Blackboard SHALL emit a "requirement.recovery_triggered" event
2. WHEN Architect proposes an alternative design, THE Blackboard SHALL emit a "design.alternative_proposed" event
3. WHEN a requirement transitions to "Unresolved", THE Blackboard SHALL emit a "requirement.unresolved" event
4. WHEN recovery exhausts max attempts, THE Scheduler SHALL emit a "recovery.exhausted" event with requirement details
5. THE Event SHALL include requirement_id, state, recovery_attempt, and timestamp in the payload

### Requirement 12: Maintain Replay Compatibility

**User Story:** As a developer, I want replay recordings to remain valid after recovery features are added, so that existing demo specs continue to work.

#### Acceptance Criteria

1. WHEN a session runs in replay mode, THE Scheduler SHALL execute recovery logic only if recovery_attempt fields exist in requirements
2. WHEN legacy replay recordings are loaded, THE System SHALL initialize recovery_attempt=0 for all requirements
3. WHEN legacy replay recordings are loaded, THE System SHALL initialize state="Pending" for all requirements
4. THE Replay Module SHALL log a warning when legacy recordings are detected
5. WHEN new recordings are captured, THE Replay Module SHALL include recovery_attempt and state fields in requirement entries

### Requirement 13: Parse Requirements File Pretty Printer

**User Story:** As a developer, I want a pretty printer for requirements.md files, so that I can format specifications consistently.

#### Acceptance Criteria

1. WHEN a requirements.md file is provided, THE Pretty_Printer SHALL parse it into a structured Requirements object
2. WHEN a Requirements object is provided, THE Pretty_Printer SHALL format it back into valid requirements.md syntax
3. FOR ALL valid Requirements objects, parsing then printing then parsing SHALL produce an equivalent object (round-trip property)
4. WHEN an invalid requirements.md file is provided, THE Parser SHALL return a descriptive error with line number
5. THE Pretty_Printer SHALL preserve glossary terms, requirement titles, user stories, and acceptance criteria
6. THE Pretty_Printer SHALL normalize whitespace and indentation to match the standard template format
