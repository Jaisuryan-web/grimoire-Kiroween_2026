# GRIMOIRE — Final Submission Kit

**Ancient Intelligence. Modern Agents.**

Kiroween 2026 | Resurrection Category

---

## 1. Project Information

| Field | Details |
|---|---|
| Project Name | GRIMOIRE |
| Hackathon | Kiroween 2026 |
| Category | Resurrection |
| Tagline | Ancient Intelligence. Modern Agents. |
| GitHub | https://github.com/Jaisuryan-web/grimoire-Kiroween_2026 |
| Live Application | https://grimoire-kiroween.onrender.com |
| Demo Video | Pending publication |
| License | MIT |
| Development Status | Completed |
| Deployment Status | Live |
| Backend Tests | 59 passed locally |

### Development Team

| Member | Role |
|---|---|
| Jaisuryan S | Team Lead, System Architect & Lead Backend Developer |
| Arunaw Rishe M | AI & Multi-Agent Systems Developer |
| Balasubramaniyan S | Research & Project Support |

---

## 2. Elevator Pitch

GRIMOIRE resurrects the classical Hearsay-II blackboard architecture for modern AI coding agents, combining collaborative intelligence, deterministic verification, bounded architectural recovery and a tamper-evident decision ledger. Integrated with Kiro through MCP, GRIMOIRE transforms software requirements into traceable, verified implementation proposals.

---

## 3. Inspiration

Modern AI agents can generate sophisticated software designs, but collaboration between independently operating agents remains challenging. Fragmented context, architectural contradictions, specification drift and probabilistic review can introduce inconsistencies into generated implementation plans.

While exploring the history of artificial intelligence, we identified Hearsay-II, a pioneering blackboard-based system developed during the 1970s. Its architecture allowed specialized knowledge sources to collaborate through a shared workspace rather than operating independently.

We recognized that this historical approach addresses challenges that remain relevant in modern multi-agent systems.

GRIMOIRE combines the collaborative principles of Hearsay-II, the deterministic production rules of classical expert systems and the cryptographically verifiable journaling principles associated with Amazon QLDB.

Our objective was to demonstrate how historical computing ideas can provide practical foundations for modern AI-assisted software engineering.

---

## 4. What It Does

GRIMOIRE provides a collaborative intelligence environment where specialized agents transform software requirements into structured implementation proposals.

Four primary agents operate through a shared blackboard:

- Architect: Generates architectural hypotheses and alternative designs.
- Developer: Produces implementation proposals.
- Critic: Challenges assumptions and identifies contradictions.
- Verifier: Evaluates proposals against deterministic security and architectural rules.

An event-driven scheduler determines eligible agent actions using a prioritized agenda.

When implementation proposals violate explicit constraints, GRIMOIRE can reject them, initiate revisions and reconsider architectural assumptions through a bounded recovery mechanism.

Significant decisions are recorded in a SHA-256 hash chain, allowing users to inspect historical decisions and detect modifications.

GRIMOIRE provides an interactive dashboard, guided demonstrations, recorded replay, live Groq inference and MCP integration with Kiro.

---

## 5. How We Built It

### Backend

The backend was implemented using Python, FastAPI and SQLite.

The blackboard organizes shared knowledge into four levels:

- L0: Requirements.
- L1: Architectural hypotheses.
- L2: Implementation proposals.
- L3: Verified decisions.

An event-driven scheduler coordinates specialized knowledge sources through activation conditions, priority calculations, cooldown constraints and execution budgets.

### Artificial Intelligence

GRIMOIRE supports Groq cloud inference, Ollama local inference and recorded replay.

The Architect, Developer and Critic use language models, while the Verifier applies deterministic rules without requiring LLM inference.

### Architectural Recovery

The bounded recovery mechanism tracks requirement states, implementation revisions and alternative architectural hypotheses.

When ordinary revisions are exhausted, the system can reconsider architectural assumptions within a defined recovery budget.

Requirements that cannot be resolved are reported rather than being accepted without sufficient verification.

### Cryptographic Ledger

A SHA-256 hash chain records significant system events and decisions.

The application demonstrates ordinary tamper detection and the importance of independently retained checkpoints when detecting a fully recomputed chain.

### Frontend

The frontend uses React, TypeScript, Vite and CSS.

It provides a guided landing experience, interactive overview dashboard, advanced blackboard, agent activity visualization, performance intelligence and ledger verification controls.

### Deployment

The application is packaged using Docker and publicly deployed on Render.

---

## 6. How We Used Kiro

Kiro played a significant role in the specification-driven development of GRIMOIRE's bounded architectural recovery mechanism and in integrating its capabilities into an AI-assisted development environment.

### Specification-Driven Development

We used Kiro's structured specification workflow to define requirements, acceptance criteria, architectural designs and implementation tasks.

The recovery specification is available in:

`.kiro/specs/requirement-recovery/`

It contains:

- requirements.md
- design.md
- tasks.md

These artifacts document requirement state tracking, bounded revisions, architectural recovery, technology constraints, termination conditions and testing expectations.

### Steering

The project contains four Kiro steering files:

- product.md
- tech.md
- structure.md
- rules.md

The rules steering file also serves as the source of explicit verification constraints for GRIMOIRE's deterministic rule engine.

This connects project-level development constraints with runtime proposal evaluation.

### Model Context Protocol

GRIMOIRE exposes five MCP tools directly to Kiro:

- ping
- import_spec
- run_session
- get_verified_plan
- verify_ledger

We successfully demonstrated a complete Authentication replay workflow from Kiro, including specification import, agent execution, verified plan generation and ledger verification.

The observed workflow achieved:

- 4/4 requirements covered.
- 20 knowledge-source executions.
- 10 implementation proposals.
- 2 objections.
- 2 rejected proposals.
- 4 accepted decisions.
- 33 ledger entries.
- Successful ledger and anchor verification.

These results were obtained using recorded replay.

### Development Tooling Disclosure

The initial implementation also used Claude Code. Subsequent development incorporated Kiro's specification workflow, steering, MCP integration, manual development and additional AI-assisted implementation.

Kiro was used meaningfully in the development and validation process. We do not claim that every component was exclusively generated using Kiro.

---

## 7. Challenges We Ran Into

### Coordinating Multiple Agents

Independent agents can generate conflicting proposals and inconsistent assumptions. Designing a shared blackboard and event-driven scheduler required careful coordination of agent responsibilities.

### Recovering Rejected Requirements

Initial implementations could exhaust their revision budgets without resolving all requirements.

We introduced bounded architectural recovery to allow reconsideration of architectural hypotheses while preventing unbounded execution.

### Preserving Replay Compatibility

Changes to internal data structures could affect previously recorded ledger hashes.

We preserved the original replay recordings and committed ledger anchors while extending the system.

### Deterministic Verification

Converting architectural and security constraints into explicit rules required balancing strict rejection policies with incomplete proposal information.

### Cryptographic Integrity

A hash chain alone cannot detect every possible historical rewrite.

We incorporated independently retained checkpoints and demonstrations showing the difference between ordinary tampering and full-chain recomputation.

### Deployment and Resource Constraints

We developed within limited development time, inference quotas and free-tier hosting resources.

Recorded replay and bounded live execution helped provide an accessible demonstration without requiring unrestricted cloud inference.

---

## 8. Accomplishments We Are Proud Of

- Implemented a working blackboard-based multi-agent intelligence platform.
- Integrated four specialized agents with an event-driven scheduler.
- Implemented eight deterministic verification rules.
- Introduced bounded architectural recovery.
- Built a SHA-256 tamper-evident decision ledger.
- Successfully connected GRIMOIRE to Kiro through five MCP tools.
- Achieved 59 passing local backend regression tests.
- Preserved original replay recordings and ledger anchors.
- Successfully demonstrated 4/4 Authentication requirement coverage.
- Observed 3/3 Upload requirement coverage in subsequent local and hosted live runs.
- Built an interactive, jury-friendly demonstration experience.
- Successfully deployed the application publicly using Docker and Render.

---

## 9. Performance and Evaluation

The historical benchmark compared a sequential Architect–Developer–Critic baseline with GRIMOIRE using the same model and demonstration specifications.

Results were collected before the architectural recovery enhancement.

| Specification | Pipeline | Remaining Violations | Coverage | Tokens | Time |
|---|---|---:|---:|---:|---:|
| Authentication | Baseline | 1 | 4/4 | 7,049 | 62s |
| Authentication | GRIMOIRE | 0 | 4/4 | 8,490 | 68s |
| Upload | Baseline | 3 | 3/3 | 5,402 | 59s |
| Upload | GRIMOIRE | 0 | 1/3 | 8,624 | 68s |

Values represent historical median results from three runs per configuration.

GRIMOIRE reduced recorded rule violations among accepted proposals, with increased token consumption and execution time.

The historical Upload benchmark also demonstrates the trade-off between strict verification and requirement coverage.

Subsequent live Upload demonstrations achieved 3/3 coverage locally and on Render. These are individual observations, not controlled benchmark results, and do not independently establish the effect of architectural recovery.

No universal performance improvements or cost savings are claimed.

---

## 10. What We Learned

- Historical AI architectures remain relevant to modern engineering challenges.
- Shared context can provide a foundation for structured agent collaboration.
- Deterministic rules complement probabilistic language model reasoning.
- Rejecting an invalid proposal is not equivalent to resolving its requirement.
- Recovery mechanisms require explicit execution and termination constraints.
- Cryptographic integrity depends on trustworthy checkpoints.
- Reproducible demonstrations are valuable when inference outputs are probabilistic.
- Specification-driven development improves the traceability of implementation decisions.

---

## 11. What's Next for GRIMOIRE

Potential future development includes:

- Repository-aware executable code verification.
- Expanded domain-specific rule libraries.
- Persistent session storage.
- Shared MCP and dashboard sessions.
- Production-grade authentication and isolation.
- Independent ledger checkpoint services.
- Larger controlled benchmark studies.
- Additional architectural recovery strategies.
- Continuous integration workflows.
- Human approval mechanisms for critical decisions.

---

## 12. Built With

- Python
- FastAPI
- React
- TypeScript
- Vite
- SQLite
- WebSockets
- Groq
- Ollama
- Model Context Protocol
- Kiro
- Claude Code
- SHA-256
- Pytest
- Hypothesis
- Docker
- Render
- Git
- GitHub

---

## 13. Demonstration Video Storyboard

Target duration: 2 minutes 50 seconds.

| Time | Scene | Demonstration |
|---|---|---|
| 0:00–0:15 | Opening | GRIMOIRE landing page and tagline |
| 0:15–0:35 | Problem and resurrection | Fragmented AI agents, Hearsay-II, expert systems and verifiable journals |
| 0:35–0:55 | Architecture | Four agents, shared blackboard and event-driven scheduler |
| 0:55–1:25 | Working demonstration | Authentication replay, rejected proposal, revised proposal and requirement coverage |
| 1:25–1:45 | Architectural recovery | Requirement tracking, bounded redesign and unresolved states |
| 1:45–2:05 | Ledger integrity | Verify ledger, simulate tampering and demonstrate forged-chain detection |
| 2:05–2:30 | Kiro integration | Specifications, steering files and actual MCP workflow |
| 2:30–2:42 | Results | Historical benchmarks, live observations and 59 passing tests |
| 2:42–2:50 | Closing | GRIMOIRE branding, live application and GitHub repository |

Use recorded replay for the primary demonstration to avoid unpredictable cloud inference delays.

Clearly disclose the synthetic legacy proposal included in the Authentication demonstration.

Use genuine recorded live inference footage if included, rather than presenting replay as live execution.

---

## 14. Known Limitations

- Verification evaluates structured proposals, not executable source code.
- Rule compliance does not guarantee software correctness or security.
- Live inference results may vary.
- Architectural recovery cannot guarantee complete requirement coverage.
- The historical Upload replay retains partial coverage.
- The ledger is tamper-evident, not immutable.
- Render free-tier hosting may experience cold starts and ephemeral storage resets.
- MCP and web sessions use separate database configurations.
- GitHub automated CI has not been independently verified.

---

## 15. Final Submission Checklist

### Development

- [x] Core blackboard architecture implemented
- [x] Multi-agent intelligence implemented
- [x] Deterministic verification implemented
- [x] Bounded architectural recovery implemented
- [x] Cryptographic decision ledger implemented
- [x] Kiro specifications created
- [x] Kiro MCP workflow validated
- [x] Recorded replay preserved
- [x] Ledger anchors preserved
- [x] Historical benchmark data preserved
- [x] 59 backend tests passed locally

### Deployment and Repository

- [x] Public GitHub repository
- [x] MIT License
- [x] Kiro configuration committed
- [x] Feature branch merged into main
- [x] Public Render deployment
- [x] Live Groq inference demonstrated
- [x] Guided jury experience validated
- [x] README updated and published
- [x] Temporary local development files removed
- [ ] Verify final README rendering
- [ ] Confirm no private credentials exist in tracked files or repository history

### Presentation and Submission

- [ ] Confirm team roles accurately reflect contributions
- [ ] Finalize demonstration video narration
- [ ] Record demonstration footage
- [ ] Edit video to less than three minutes
- [ ] Upload public video to YouTube
- [ ] Add video URL to README and submission kit
- [ ] Complete Devpost project information
- [ ] Add project screenshots
- [ ] Complete Kiro usage write-up
- [ ] Confirm team registration and eligibility
- [ ] Review final submission requirements
- [ ] Verify public application, repository and video links
- [ ] Submit before the official deadline

---

**GRIMOIRE — Ancient Intelligence. Modern Agents.**

Resurrecting the past. Engineering the future.