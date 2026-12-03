# GRIMOIRE - product steering
GRIMOIRE resurrects the Hearsay-II blackboard architecture (1976) for AI coding agents.

## Vocabulary (use these exact terms in code, UI and docs)
- Blackboard: shared workspace with levels L0 Requirement, L1 Design, L2 Implementation, L3 Decision.
- Knowledge source (KS): Architect, Developer, Critic, Verifier.
- KSI: a KS instantiation queued on the agenda when a KS precondition matches.
- Agenda: priority queue of KSIs. Focus of control: scheduler picks highest priority.
- Verdict: PASS | FAIL | UNKNOWN | NA. Missing evidence is UNKNOWN, never PASS.
- Ledger: append-only SHA-256 hash chain (QLDB-inspired, tamper-evident, NOT immutable).
- Anchor: ledger head hash stored outside the DB (tasks.md, demo/anchors.json).

## MVP scope (do not exceed)
- 4 KS, 8 rules, 1 UI screen, 4 MCP tools, 2 demo specs, replay + capped live mode, 1 baseline benchmark.

## Out of scope
- Vector DB/RAG, ORM, auth/users, UI kits, graph libraries, executing uploaded code,
  extra agents, cloud infra beyond one container.

## Principles
- Deterministic core: scheduler, rules and ledger never call an LLM.
- Every blackboard write is ledgered before its event is emitted.
- Seeded test proposals are marked is_fixture=1 and labelled in the UI.
- Small files (< 250 lines). No new dependencies without asking.
