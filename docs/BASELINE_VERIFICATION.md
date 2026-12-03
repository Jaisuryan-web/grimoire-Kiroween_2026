**# GRIMOIRE — Phase 1: Scheduler Intelligence and Requirement Recovery**



**Act as a senior AI systems architect and Python backend engineer working on the existing GRIMOIRE repository.**



**Do not rebuild the project from scratch.**



**## Current Verified State**



**- FastAPI backend and React frontend run successfully.**

**- All 36 existing backend tests pass.**

**- Groq GPT-OSS 120B live inference works.**

**- Authentication replay coverage: 4/4.**

**- Authentication live coverage: 4/4.**

**- Upload replay coverage: 2/3.**

**- Upload live coverage: 2/3.**

**- Upload live execution produced six rejected proposals.**

**- Multiple proposals failed ARC-002.**

**- Sessions can display "done" despite incomplete requirement coverage.**



**## Task 1: Root Cause Analysis**



**Inspect the existing implementation, particularly:**



**- backend/scheduler.py**

**- backend/blackboard.py**

**- backend/ks/architect.py**

**- backend/ks/developer.py**

**- backend/ks/critic.py**

**- backend/ks/verifier.py**

**- backend/rules/engine.py**

**- backend/metrics.py**

**- backend/service.py**

**- backend/prompts/**

**- .kiro/steering/**

**- demo/specs/upload/**



**Confirm the actual reason for incomplete upload requirement coverage.**



**Identify the unresolved requirement, exact rejected technologies, revision limits, scheduler termination conditions and relevant rule feedback.**



**Check whether the Developer and Architect receive the approved technology constraints.**



**## Task 2: Bounded Architectural Recovery**



**Design a recovery mechanism where:**



**1. The Developer receives precise rejection reasons.**

**2. The Developer attempts a bounded revision.**

**3. If revisions fail, the Architect receives the rejection history.**

**4. The Architect proposes an alternative compliant design.**

**5. The Developer generates a new implementation proposal.**

**6. The Critic reviews the current revision.**

**7. The Verifier evaluates applicable deterministic rules.**

**8. Requirement coverage is recalculated.**



**Prevent infinite loops, duplicate agenda entries and repeated equivalent proposals.**



**Respect existing token budgets and maximum execution limits.**



**## Task 3: Accurate Requirement Tracking**



**Track requirements individually using meaningful states such as:**



**- Pending**

**- In progress**

**- Covered**

**- Rejected**

**- Recovering**

**- Unresolved**



**Coverage must depend on valid, current accepted decisions, not merely the existence of a proposal.**



**## Task 4: Accurate Session Status**



**Distinguish between:**



**- Running**

**- Completed**

**- Incomplete**

**- Budget exhausted**

**- Failed**



**Do not report complete success when mandatory requirements remain uncovered.**



**## Constraints**



**- Preserve the Hearsay-II blackboard architecture.**

**- Preserve all four knowledge sources.**

**- Preserve deterministic verification rules.**

**- Do not weaken ARC-002 to manufacture successful results.**

**- Do not hardcode 100% coverage.**

**- Do not fabricate benchmark results.**

**- Preserve ledger integrity.**

**- Do not silently fall back from live inference to replay.**

**- Do not expose or modify API credentials.**

**- Do not overwrite existing replay recordings.**

**- Avoid unnecessary dependencies.**

**- Do not modify the frontend during this phase.**

**- Do not commit, push or deploy without approval.**



**## Kiro Specification Workflow**



**Create a focused Kiro specification under .kiro/specs/requirement-recovery/ containing:**



**- requirements.md**

**- design.md**

**- tasks.md**



**Include acceptance criteria, data models, correctness properties, regression tests and a bounded implementation plan.**



**## Execution Instructions**



**For now, perform root cause analysis and create the specification documents only.**



**Report:**



**1. Confirmed root cause.**

**2. Uncovered requirement.**

**3. Proposed architectural changes.**

**4. Files requiring modification.**

**5. Testing strategy.**

**6. Risks to replay compatibility.**

**7. Implementation task sequence.**



**Wait for my approval before modifying backend implementation files.**

