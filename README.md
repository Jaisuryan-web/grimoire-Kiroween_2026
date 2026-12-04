<div align="center">

# GRIMOIRE

### Ancient Intelligence. Modern Agents.

**Resurrecting classical AI architecture for the next generation of intelligent software engineering.**

![Kiroween](https://img.shields.io/badge/Kiroween-2026-A78BFA?style=for-the-badge)
![Category](https://img.shields.io/badge/Category-Resurrection-86EFAC?style=for-the-badge)
![License](https://img.shields.io/badge/License-MIT-blue?style=for-the-badge)
![Tests](https://img.shields.io/badge/Local_Tests-59_Passed-22C55E?style=for-the-badge)

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?style=flat-square&logo=react&logoColor=61DAFB)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white)
![Groq](https://img.shields.io/badge/Groq-Inference-F55036?style=flat-square)
![MCP](https://img.shields.io/badge/MCP-Integrated-A78BFA?style=flat-square)

[Live Application](https://grimoire-kiroween.onrender.com) · [GitHub Repository](https://github.com/Jaisuryan-web/grimoire-Kiroween_2026) · [Kiro Specifications](.kiro/specs/requirement-recovery)

**Built for Kiroween 2026 | Resurrection Category**

</div>

---

## 01. Overview

GRIMOIRE is a multi-agent intelligence platform that resurrects the classical blackboard architecture pioneered by Hearsay-II in the 1970s and adapts it to modern AI-assisted software engineering.

Instead of allowing AI agents to operate independently with fragmented context, GRIMOIRE introduces a shared intelligence workspace where specialized agents collaborate, challenge architectural decisions, verify implementation proposals and recover from rejected designs.

Every significant decision is recorded in a cryptographically linked, tamper-evident ledger.

GRIMOIRE combines three historical computing paradigms:

- Blackboard-based artificial intelligence.
- Deterministic expert-system verification.
- Cryptographically verifiable transaction journals.

The result is a specification-driven planning environment that prioritizes collaboration, constraint enforcement, traceability and accountability.

> Modern AI agents generate intelligence. GRIMOIRE provides a structured environment in which that intelligence can collaborate, be challenged and be verified.

---

## 02. Experience GRIMOIRE

### Live Application

**https://grimoire-kiroween.onrender.com**

The application provides two primary experiences:

- **Guided Demo:** An interactive walkthrough explaining GRIMOIRE's architecture, agent collaboration, verification and ledger integrity.
- **Control Room:** A detailed engineering dashboard for exploring agent decisions, requirements, scheduler activity, benchmarks and cryptographic verification.

The hosted application supports recorded replay demonstrations and rate-limited live inference powered by Groq.

**Demo video:** Pending publication.

> The application is hosted on Render's free tier. The first request after an idle period may take approximately one minute.

### Recommended Walkthrough

1. Open the live application.
2. Select **Start Guided Demo**.
3. Run the Authentication replay demonstration.
4. Explore the shared blackboard and agent decisions.
5. Inspect rejected and accepted implementation proposals.
6. Export the verified implementation plan.
7. Verify the ledger.
8. Simulate tampering and a forged hash chain.

No API key or local installation is required for the hosted replay experience.

---

## 03. The Problem

Modern AI coding agents are powerful, but their collaboration introduces several engineering challenges.

| Challenge | Consequence |
|---|---|
| Fragmented agent context | Agents make inconsistent assumptions |
| Architectural contradictions | Incompatible implementation proposals |
| Specification drift | Generated designs violate project requirements |
| Probabilistic review | AI-generated mistakes may survive AI review |
| Limited accountability | Decisions become difficult to trace |
| Failed revisions | Requirements remain unresolved |
| Missing audit mechanisms | Historical decisions are difficult to verify |

For example, an AI agent may recommend MongoDB when PostgreSQL is explicitly required, or propose insecure password storage despite defined security constraints.

GRIMOIRE addresses these problems through shared context, explicit verification rules, bounded architectural recovery and an auditable decision history.

---

## 04. Resurrection: Bringing Classical AI Back

GRIMOIRE revisits historical computing ideas and adapts them to contemporary AI engineering.

| Historical Technology | Original Concept | GRIMOIRE Adaptation |
|---|---|---|
| Hearsay-II, 1970s | Shared blackboard for cooperative problem-solving | Multi-agent intelligence workspace |
| Knowledge Sources | Specialized components activated by shared knowledge | Architect, Developer, Critic and Verifier agents |
| Focus-of-Control Scheduler | Dynamic selection of knowledge-source actions | Event-driven priority agenda |
| MYCIN-era Expert Systems | Explicit production rules | Deterministic security and architectural verification |
| Amazon QLDB-inspired Journaling | Cryptographically verifiable transaction history | SHA-256 decision ledger with external checkpoints |

GRIMOIRE does not recreate these historical systems verbatim. It resurrects their architectural principles and applies them to modern large language model workflows.

The ledger is inspired by QLDB's verifiable journaling principles. GRIMOIRE does not depend on the Amazon QLDB service.

---

## 05. System Architecture

```mermaid
flowchart TD
    K[Kiro IDE] --> M[MCP Server]
    M --> B[Blackboard Workspace]

    U[Interactive Dashboard] <--> A[FastAPI REST and WebSocket API]
    A <--> B

    B --> S[Event-Driven Scheduler]
    S --> AR[Architect]
    S --> D[Developer]
    S --> C[Critic]
    S --> V[Deterministic Verifier]

    AR --> B
    D --> B
    C --> B
    V --> B

    AR <--> L[LLM Provider Layer]
    D <--> L
    C <--> L

    L --> G[Groq]
    L --> O[Ollama]
    L --> R[Recorded Replay]

    V --> E[Rule Engine]
    E --> P[Kiro Steering Rules]

    B --> H[SHA-256 Decision Ledger]
    H --> T[Ledger Verification]
    T --> X[External Checkpoints]
```

The MCP server and web application use the same architectural components but operate as separate processes with independently configured SQLite databases.

### Blackboard Knowledge Levels

| Level | Knowledge Type | Purpose |
|---|---|---|
| L0 | Requirements | Defines what must be achieved |
| L1 | Architecture | Records architectural hypotheses and design decisions |
| L2 | Implementation | Contains structured implementation proposals |
| L3 | Decisions | Records verification and acceptance outcomes |

Agents interact through the blackboard rather than relying exclusively on isolated conversation histories.

### Event-Driven Scheduling

GRIMOIRE dynamically schedules knowledge-source instances based on their eligibility and priority.

The scheduling mechanism considers:

- Knowledge-source activation conditions.
- Priority and knowledge-level weights.
- Staleness.
- Cooldown constraints.
- Execution budgets.
- Requirement recovery events.

The scheduler, deterministic rule engine and ledger do not require LLM inference.

---

## 06. Specialized Agent Intelligence

| Agent | Responsibility | Intelligence Type |
|---|---|---|
| Architect | Generates architectural hypotheses and alternative designs | LLM |
| Developer | Produces structured implementation proposals | LLM |
| Critic | Identifies contradictions and challenges proposals | LLM |
| Verifier | Evaluates explicit security and architectural constraints | Deterministic rules |

### Collaborative Workflow

```mermaid
flowchart LR
    A[Import Requirements] --> B[Architectural Design]
    B --> C[Implementation Proposal]
    C --> D[Shared Blackboard]
    D --> E[Critic]
    D --> F[Verifier]
    E --> D
    F --> G{Rule Evaluation}
    G -->|Accepted| H[Verified Decision]
    G -->|Rejected| I[Revision or Recovery]
    I --> D
    H --> J[Implementation Plan]
```

The agents operate through an event-driven agenda. The diagram illustrates their conceptual responsibilities rather than a mandatory fixed execution sequence.

Unlike systems that rely entirely on LLM-generated review, GRIMOIRE introduces deterministic evaluation of explicitly defined constraints.

---

## 07. Bounded Architectural Recovery

A rejected implementation proposal should not automatically result in an abandoned requirement.

GRIMOIRE introduces a bounded recovery mechanism that allows the system to reconsider architectural assumptions when ordinary implementation revisions are exhausted.

```mermaid
flowchart TD
    A[Requirement] --> B[Architectural Hypothesis]
    B --> C[Implementation Proposal]
    C --> D[Deterministic Verification]
    D --> E{Accepted?}

    E -->|Yes| F[Requirement Covered]
    E -->|No| G{Revision Budget Available?}

    G -->|Yes| H[Revise Implementation]
    H --> C

    G -->|No| I{Recovery Budget Available?}
    I -->|Yes| J[Alternative Architecture]
    J --> C

    I -->|No| K[Requirement Unresolved]

    F --> L[Update Coverage and Ledger]
    K --> L
```

### Recovery Capabilities

- Requirement-level state tracking.
- Structured verification feedback.
- Bounded implementation revisions.
- Alternative architectural hypotheses.
- Technology constraint extraction.
- Recovery-attempt tracking.
- Explicit unresolved requirement reporting.
- Session completion and budget-exhaustion reporting.

The recovery mechanism is designed to avoid unbounded revision loops and does not force acceptance of invalid proposals.

Its design and implementation are documented in the Kiro specification:

[Requirement Recovery Specification](.kiro/specs/requirement-recovery)

---

## 08. Deterministic Verification Engine

GRIMOIRE evaluates structured implementation proposals using eight explicit verification rules.

| Rule | Verification Objective |
|---|---|
| SEC-001 | Secure password storage |
| SEC-002 | Prevention of embedded credentials |
| SEC-003 | Rate-limiting requirements |
| ARC-001 | Architectural consistency |
| ARC-002 | Approved technology constraints |
| REQ-001 | Requirement coverage |
| CON-001 | Contradictory implementation proposals |
| TST-001 | Presence of test criteria |

The rule engine produces four possible verdicts:

- **PASS:** The evaluated constraint is satisfied.
- **FAIL:** A constraint violation is detected.
- **UNKNOWN:** Available proposal information is insufficient.
- **NA:** The rule is not applicable.

Rules are defined through [Kiro steering documentation](.kiro/steering/rules.md), allowing explicit project constraints to influence runtime verification.

Acceptance depends on the applicable rule severity and rejection policy.

Verification evaluates structured proposals. It does not constitute formal verification of executable source code.

---

## 09. Cryptographic Decision Ledger

GRIMOIRE records significant blackboard operations and agent decisions in a SHA-256 hash chain.

Each ledger entry contains information such as:

- Sequence number.
- Timestamp.
- Session identifier.
- Event type.
- Event payload.
- Previous block hash.
- Current block hash.

```mermaid
flowchart LR
    A["Genesis Hash"] --> B["Block 1"]
    B --> C["Block 2"]
    C --> D["Block 3"]
    D --> E["Ledger Head"]
    E --> F["External Anchor"]
```

The hash construction incorporates the previous hash, sequence number, timestamp, event type and canonicalized event payload.

### Integrity Demonstrations

| Operation | Purpose |
|---|---|
| Verify Ledger | Recomputes hashes and checks chain consistency |
| Simulate Tamper | Demonstrates detection of modified historical data |
| Forge Chain | Demonstrates why an independently retained anchor is necessary to detect a fully recomputed chain |

External checkpoints can be retained in Git-tracked implementation plans and recorded demonstration anchors.

The ledger is **tamper-evident, not immutable or tamper-proof**. Its ability to detect a complete rewrite depends on the integrity of an independently trusted checkpoint.

---

## 10. Built with Kiro

Kiro was used for specification-driven development and integration of GRIMOIRE's architectural recovery capabilities.

The initial implementation also used Claude Code. Subsequent development incorporated Kiro specifications, steering files, MCP integration, manual implementation work and AI-assisted development.

### Kiro Specifications

The bounded requirement recovery feature was developed through Kiro's structured specification workflow.

```text
.kiro/
├── steering/
│   ├── product.md
│   ├── tech.md
│   ├── rules.md
│   └── structure.md
├── specs/
│   └── requirement-recovery/
│       ├── .config.kiro
│       ├── requirements.md
│       ├── design.md
│       └── tasks.md
└── settings/
    └── mcp.json
```

| Kiro Capability | Application in GRIMOIRE |
|---|---|
| Requirements specification | Defines recovery behaviour and acceptance criteria |
| Design specification | Documents state transitions and architectural constraints |
| Implementation tasks | Organizes development into bounded implementation stages |
| Product steering | Maintains product goals and scope |
| Technology steering | Defines technical architecture and stack |
| Rules steering | Supplies explicit constraints to the deterministic verifier |
| MCP integration | Exposes GRIMOIRE functionality directly within Kiro |

### Kiro Development Workflow

```mermaid
flowchart TD
    A[Kiro Requirements] --> B[Kiro Design]
    B --> C[Implementation Tasks]
    C --> D[GRIMOIRE Development]
    D --> E[Regression Testing]
    E --> F[Kiro MCP Integration]
    F --> G[Verified Implementation Plan]
    G --> H[Ledger Anchor]
```

Kiro's role extends beyond generating development documentation. GRIMOIRE exposes its planning and verification functionality through MCP tools that can be invoked directly from Kiro.

---

## 11. Model Context Protocol Integration

GRIMOIRE provides five MCP tools.

| Tool | Function |
|---|---|
| `ping` | Checks server connectivity |
| `import_spec` | Imports requirements from a workspace specification |
| `run_session` | Executes a bounded agent collaboration session |
| `get_verified_plan` | Returns accepted implementation decisions and verification evidence |
| `verify_ledger` | Checks cryptographic ledger integrity |

### Validated Kiro MCP Workflow

The following workflow was successfully executed from Kiro using the recorded Authentication demonstration:

| Metric | Observed Result |
|---|---:|
| Requirements covered | 4/4 |
| Knowledge-source executions | 20 |
| Implementation proposals | 10 |
| Objections | 2 |
| Rejections | 2 |
| Accepted decisions | 4 |
| Remaining recorded violations | 0 |
| Ledger entries | 33 |
| Ledger verification | Passed |
| Anchor verification | Passed |

These are recorded replay results, not fresh cloud inference measurements.

### Verified Plan Output

A verified plan contains accepted implementation decisions, associated rule evidence and a ledger checkpoint.

Example:

```markdown
- [ ] Implement secure password hashing
      Verification: SEC-001 PASS, ARC-002 PASS
```

The plan can include an anchor in the following format:

```text
<!-- grimoire-ledger-anchor seq=N hash=... -->
```

Retaining this checkpoint in Git allows later verification against an independently stored reference.

---

## 12. Interactive Intelligence Dashboard

GRIMOIRE provides a visual interface for understanding agent collaboration and system behaviour.

### Dashboard Capabilities

- Real-time requirement coverage.
- Agent activity visualization.
- Interactive blackboard knowledge levels.
- Scheduler and agenda inspection.
- Accepted and rejected proposal tracking.
- Requirement recovery indicators.
- Verified plan export.
- Cryptographic ledger inspection.
- Tamper and forgery simulations.
- Historical benchmark visualization.
- Recorded replay and live inference controls.

The interface includes a guided landing experience, an overview dashboard and an advanced engineering control room.

The visual design uses a dark intelligence-workspace aesthetic with emerald and violet accents, interactive neural particles, responsive layouts and reduced-motion support.

---

## 13. Performance Intelligence

### Historical Controlled Benchmark

The following results were recorded before the bounded architectural recovery enhancement.

The benchmark compares a sequential Architect–Developer–Critic baseline against GRIMOIRE using the same demonstration specifications and Groq `openai/gpt-oss-120b` model.

Results represent the median of three runs, with available ranges shown in parentheses. Fixtures were disabled.

| Spec | Pipeline | Violations Remaining | Coverage | LLM Calls | Tokens | Time |
|---|---|---:|---:|---:|---:|---:|
| Authentication | Baseline | 1 (1–2) | 4/4 | 12 | 7,049 | 62s |
| Authentication | GRIMOIRE | 0 | 4/4 (3–4) | 14 (13–17) | 8,490 | 68s (66–116) |
| Upload | Baseline | 3 (3–4) | 3/3 | 9 (9–11) | 5,402 | 59s |
| Upload | GRIMOIRE | 0 | 1/3 (1–2) | 12 (12–13) | 8,624 | 68s |

Source: [Recorded Benchmark Data](demo/benchmark.json)

### Interpretation

The historical benchmark demonstrates that deterministic verification can reduce recorded violations among accepted proposals.

However, this introduces measurable trade-offs:

- Approximately 20–60% higher token consumption.
- Increased execution time.
- Reduced requirement coverage when rejected proposals cannot be resolved.

Violations are measured on accepted proposals only, while the baseline accepts proposals without deterministic verification.

These results compare complete pipeline configurations and do not independently establish the effect of the scheduler.

No inference cost savings or universal performance improvements are claimed.

### Subsequent Live Validation

After the architectural recovery enhancement, additional live demonstrations were performed using Groq.

| Observation | Requirement Coverage |
|---|---:|
| Earlier Authentication live run | 4/4 |
| Earlier Upload live run | 2/3 |
| Subsequent local Upload live run | 3/3 |
| Subsequent hosted Upload live run | 3/3 |

These observations are individual live runs, not a replacement for the controlled benchmark.

The successful subsequent Upload runs did not require architectural recovery to resolve rejected proposals. They therefore demonstrate successful live execution but do not independently prove that recovery caused the improved coverage.

Recovery behaviour is additionally exercised through offline regression tests.

The original recorded demonstrations and benchmark evidence remain preserved.

---

## 14. Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Backend | Python, FastAPI, Uvicorn |
| Database | SQLite |
| Real-time communication | WebSockets |
| Cloud inference | Groq |
| Local inference | Ollama |
| Recorded inference | Replay cache |
| Agent integration | Model Context Protocol |
| Specification-driven development | Kiro |
| Cryptographic verification | SHA-256 |
| Testing | Pytest, Hypothesis |
| Containerization | Docker |
| Cloud deployment | Render |
| Version control | Git and GitHub |

---

## 15. Repository Structure

```text
grimoire-Kiroween_2026/
├── .kiro/
│   ├── steering/
│   ├── specs/
│   └── settings/
├── backend/
│   ├── app.py
│   ├── blackboard.py
│   ├── scheduler.py
│   ├── ledger.py
│   ├── events.py
│   ├── models.py
│   ├── db.py
│   ├── llm.py
│   ├── live.py
│   ├── baseline.py
│   ├── metrics.py
│   ├── service.py
│   ├── spec_import.py
│   ├── mcp_server.py
│   ├── cli.py
│   ├── ks/
│   ├── rules/
│   ├── prompts/
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── App.tsx
│   │   ├── api.ts
│   │   ├── state.ts
│   │   └── index.css
│   └── package.json
├── demo/
│   ├── specs/
│   ├── replay_cache.json
│   ├── anchors.json
│   └── benchmark.json
├── docs/
│   └── BASELINE_VERIFICATION.md
├── .env.example
├── Dockerfile
├── render.yaml
├── README.md
└── LICENSE
```

---

## 16. Getting Started

### Prerequisites

- Python 3.11 or compatible version.
- Node.js 20 or later.
- Git.
- Docker, optionally.
- Kiro IDE, optionally, for MCP and specification workflows.

### Clone the Repository

```bash
git clone https://github.com/Jaisuryan-web/grimoire-Kiroween_2026.git
cd grimoire-Kiroween_2026
```

### Windows PowerShell

Create the Python environment:

```powershell
python -m venv .gvenv

.\.gvenv\Scripts\Activate.ps1

python -m pip install -r backend/requirements.txt

Copy-Item .env.example .env
```

Start the backend:

```powershell
.\.gvenv\Scripts\python.exe -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

Open a separate terminal from the project root:

```powershell
cd frontend

npm.cmd ci

npm.cmd run dev -- --host 127.0.0.1
```

### Linux and macOS

```bash
python3 -m venv .gvenv

source .gvenv/bin/activate

python -m pip install -r backend/requirements.txt

cp .env.example .env

python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

Open a separate terminal from the project root:

```bash
cd frontend

npm ci

npm run dev -- --host 127.0.0.1
```

### Access the Application

| Service | URL |
|---|---|
| Frontend | http://127.0.0.1:5173 |
| Backend | http://127.0.0.1:8000 |
| API documentation | http://127.0.0.1:8000/docs |
| Health endpoint | http://127.0.0.1:8000/health |

---

## 17. Inference Configuration

GRIMOIRE supports recorded replay, cloud inference and local inference.

### Replay Mode

Replay mode uses recorded model responses and does not require an external API key.

```env
LLM_MODE=replay
DEMO_SEED=1
DEMO_FIXED_CLOCK=1
DEMO_FIXTURES=1
RECORD=0
LIVE_ENABLED=0
```

### Groq Live Inference

Create a Groq API key at:

https://console.groq.com/keys

Configure the local `.env` file:

```env
LLM_MODE=replay
GROQ_BASE_URL=https://api.groq.com/openai/v1
GROQ_MODEL=openai/gpt-oss-120b
GROQ_API_KEY=your_api_key_here
GROQ_TPM=8000

LIVE_ENABLED=1
LIVE_MAX_KSIS=40
LIVE_RUNS_PER_IP_HOUR=1
LIVE_RUNS_PER_DAY=10

RECORD=0
```

This retains replay as the default mode while enabling live Groq execution.

### Ollama Local Inference

Install Ollama and download a compatible model:

```bash
ollama pull llama3.1:8b
```

Configure:

```env
LLM_MODE=local
LLM_BASE_URL=http://localhost:11434/v1
LLM_MODEL=llama3.1:8b
LLM_API_KEY=ollama
```

Local inference quality and execution time depend on the selected model and available hardware.

Never commit real API credentials or private `.env` files.

---

## 18. Running with Docker

```bash
docker build -t grimoire .
```

```bash
docker run --rm -p 8000:8000 grimoire
```

Open:

http://localhost:8000

The Docker image builds the frontend and serves the production application through FastAPI.

The public deployment uses a Docker-based Render service.

---

## 19. Connecting GRIMOIRE to Kiro

The MCP configuration is available at:

`.kiro/settings/mcp.json`

The checked-in configuration uses a workspace-relative Windows Python environment.

For Windows:

```text
./.gvenv/Scripts/python.exe
```

For Linux or macOS, adjust the MCP command to:

```text
./.gvenv/bin/python
```

If relative paths are not resolved correctly by the MCP client, use the absolute path to your local virtual environment without committing machine-specific configuration.

Reload Kiro and verify that the GRIMOIRE MCP server is connected.

Example workflow:

```text
1. ping()
2. import_spec("demo/specs/auth/requirements.md")
3. run_session(session_id, max_ksis=40)
4. get_verified_plan(session_id)
5. verify_ledger(anchor_seq, anchor_hash)
```

Use the session identifier and anchor values returned by the preceding tool calls.

The MCP server uses a separately configured SQLite database. MCP sessions are not automatically synchronized with the hosted web dashboard.

---

## 20. Testing and Validation

Run the backend regression suite:

```bash
python -m pytest backend/tests -q
```

Latest locally verified result:

```text
59 passed in 23.69s
```

The test suite covers components including:

- Blackboard operations.
- Agent activation and technology constraints.
- Requirement state transitions.
- Bounded architectural recovery.
- Scheduler behaviour.
- Deterministic verification.
- Ledger integrity.
- External anchor verification.
- Replay compatibility.
- API functionality.
- Live execution limits.

### Validation Summary

| Component | Status |
|---|---|
| Backend regression suite | 59 tests passed locally |
| Frontend production build | Previously validated |
| Recorded replay compatibility | Preserved |
| Committed ledger anchors | Preserved |
| Kiro MCP workflow | Validated |
| Public Render deployment | Validated |
| Live Groq inference | Validated |
| Guided jury experience | Validated by project team |
| GitHub automated CI | Not independently verified |

Baseline development verification is documented in [BASELINE_VERIFICATION.md](docs/BASELINE_VERIFICATION.md).

---

## 21. Limitations and Responsible Interpretation

GRIMOIRE is a research-oriented engineering prototype developed for a hackathon.

- Deterministic rules evaluate structured proposals rather than executable source code.
- Passing verification rules does not guarantee that generated software is correct, secure or production-ready.
- LLM-generated architectural decisions remain probabilistic.
- Bounded recovery cannot guarantee that every requirement will be resolved.
- The historical Upload replay retains partial requirement coverage.
- The Authentication replay contains one disclosed synthetic legacy proposal demonstrating rejection and revision.
- Controlled benchmark results were collected before the architectural recovery enhancement.
- Subsequent live observations are not controlled comparative experiments.
- Live inference is subject to provider availability, token limits and application-level execution caps.
- Hosted execution caps are not a substitute for production-grade authentication or abuse prevention.
- The ledger is tamper-evident rather than immutable.
- Render free-tier hosting may experience cold starts and ephemeral database resets.
- MCP and web sessions currently use separate database configurations.

---

## 22. Future Roadmap

Potential future extensions include:

- Repository-aware executable code verification.
- Expanded domain-specific rule libraries.
- Persistent production-grade session storage.
- Shared MCP and dashboard session management.
- Stronger authentication and multi-tenant isolation.
- Independently trusted ledger checkpoint services.
- Larger controlled benchmark studies.
- Additional requirement recovery strategies.
- Integration with continuous integration pipelines.
- Human approval workflows for critical architectural decisions.

These are proposed future enhancements, not features claimed to be implemented in the current release.

---

## 23. Team and Acknowledgements

GRIMOIRE is an independent student-led project developed for the **Kiroween 2026 Hackathon — Resurrection Category**.

### Development Team

| Member                 |                   Role                               |
|---                     |------------------------------------------------------|
| **Jaisuryan S**        | Team Lead, System Architect & Lead Backend Developer |
| **Arunaw Rishe M**     | AI & Multi-Agent Systems Developer                   |
| **Balasubramaniyan S** | Research & Project Support                           |

### Acknowledgements

GRIMOIRE draws inspiration from the researchers and engineers behind Hearsay-II, classical expert systems and cryptographically verifiable database journals.

The project also acknowledges the open-source communities behind Python, FastAPI, React, SQLite, Docker and the Model Context Protocol, alongside the development and inference tooling provided by Kiro, Claude Code, Groq and Ollama.

---

## 24. License

This project is released under the MIT License.

See [LICENSE](LICENSE) for details.

---

<div align="center">

## GRIMOIRE

### Ancient Intelligence. Modern Agents.

**Resurrecting the past. Engineering the future.**

[Explore GRIMOIRE](https://grimoire-kiroween.onrender.com) · [View Source Code](https://github.com/Jaisuryan-web/grimoire-Kiroween_2026)

Developed for Kiroween 2026.

</div>