# GRIMOIRE — Ancient Intelligence. Modern Agents.

In 1976, AI programs learned to think together on a shared blackboard. GRIMOIRE brings that forgotten
architecture back so today's AI agents collaborate, verify each other and leave a tamper-evident trail.

- Live demo: {{DEMO_URL}} (Render free tier: first load after idle takes ~1 minute)
- Video (3 min): {{VIDEO_URL}}
- CI: ![ci]({{REPO_URL}}/actions/workflows/ci.yml/badge.svg)

## What we resurrected

| 1976 | 2026 (GRIMOIRE) |
|------|-----------------|
| Hearsay-II blackboard: levels from signal to sentence | Blackboard levels L0 Requirement → L1 Design → L2 Implementation → L3 Decision |
| Knowledge sources with preconditions | Architect, Developer, Critic (LLM) and Verifier (deterministic rules, no LLM) |
| Focus-of-control scheduler over an agenda of KSIs | Agenda with `priority = rate × level weight × (1 − staleness)`, cooldown, budget |
| Expert-system rules (MYCIN-era production rules) | 8 rules in `.kiro/steering/rules.md`, verdicts PASS / FAIL / UNKNOWN / NA |
| Verifiable journal (QLDB-style ledger) | SHA-256 hash chain, head anchored outside the DB (`tasks.md` in Git, `demo/anchors.json`) |

## Problem and impact

AI coding agents work from separate contexts, contradict each other, drift from the spec (MongoDB when
PostgreSQL is required), slip insecure designs through (plaintext passwords) and leave no trace of who
decided what. LLM-judges-LLM review is probabilistic and cannot enforce explicit constraints.

Benchmark (`python -m backend.cli benchmark`, Groq `openai/gpt-oss-120b`, same model and specs, median of 3 runs, range in brackets, no fixtures):

| Spec | Pipeline | Violations remaining | Requirements covered | LLM calls | Tokens | Seconds |
|------|----------|----------------------|----------------------|-----------|--------|---------|
| auth | Baseline (Architect, Developer, Critic; no Verifier) | 1 (1-2) | 4/4 | 12 | 7,049 | 62 |
| auth | GRIMOIRE | 0 | 4/4 (3-4) | 14 (13-17) | 8,490 | 68 (66-116) |
| upload | Baseline | 3 (3-4) | 3/3 | 9 (9-11) | 5,402 | 59 |
| upload | GRIMOIRE | 0 | 1/3 (1-2) | 12 (12-13) | 8,624 | 68 |

Reading it honestly: GRIMOIRE ends with no rule violations in the accepted plan, while the baseline ships
1-3. The price is about 20-60% more tokens and, on upload, fewer requirements covered: proposals that the
Verifier rejects and cannot fix within 2 revisions are dropped, so the requirement stays uncovered (REQ-001
reports it). Violations are counted on accepted proposals only; the baseline accepts everything. Numbers come
only from `demo/benchmark.json`. No cost savings are claimed.

## Architecture

```
Kiro / Claude Code ──MCP stdio──> mcp_server.py ──┐            React UI (levels | agenda | ledger | bench)
                                                  v                        ^ WebSocket /ws
 Scheduler (agenda, KSIs) <──events── BLACKBOARD (SQLite) ──append──> Ledger (SHA-256 chain, verify(anchor))
        │ runs one KSI                     ^ writes
        v                                  │
 Architect | Developer | Critic (llm.py: Ollama | Groq | replay)   Verifier (rules from rules.md)
```

Every blackboard write is appended to the ledger before its event is emitted. Scheduler, rules and ledger
never call an LLM. Backend modules: `app.py` (REST/WS/static), `blackboard.py`, `ledger.py`, `events.py`,
`scheduler.py`, `ks/` (architect, developer, critic, verifier, legacy fixture), `rules/engine.py`, `llm.py`,
`live.py` (live caps), `baseline.py`, `metrics.py`, `spec_import.py`, `service.py`, `cli.py`, `mcp_server.py`.

## Agent tooling

Built with Claude Code. The `.kiro/` folder holds the steering files (`product.md`, `tech.md`, `rules.md`,
`structure.md`); `rules.md` doubles as the Verifier's rule source, so editing the table changes behaviour.
MCP registration for Kiro is in `.kiro/settings/mcp.json`, for Claude Code in `.mcp.json`.

## Run locally

```bash
python -m venv .venv && .venv/Scripts/activate      # Linux/macOS: source .venv/bin/activate
pip install -r backend/requirements.txt && cp .env.example .env
cd frontend && npm ci && npm run build -- --outDir ../backend/static && cd ..
uvicorn backend.app:app --port 8000                 # open http://localhost:8000
```

Frontend dev server: `cd frontend && npm run dev` (proxies API and `/ws` to :8000).

Record the replay cache and anchors (Groq: set `GROQ_API_KEY` in `.env`; Ollama: `LLM_MODE=local`):

```bash
LLM_MODE=cloud RECORD=1 python -m backend.cli run --spec auth
LLM_MODE=cloud RECORD=1 python -m backend.cli run --spec upload
python -m backend.cli anchors
LLM_MODE=cloud python -m backend.cli benchmark --spec auth --runs 3
```

Docker (replay mode): `docker build -t grimoire . && docker run -p 8000:8000 grimoire`

Tests: `pytest -q backend/tests`

## Using GRIMOIRE over MCP

Tools: `import_spec(path)`, `run_session(session_id, max_ksis)`, `get_verified_plan(session_id, out_path?)`,
`verify_ledger(anchor_seq?, anchor_hash?)` (plus `ping`). `get_verified_plan` returns lines like
`- [ ] Argon2 password hashing (verified: SEC-001 PASS, ARC-002 PASS)` and ends with
`<!-- grimoire-ledger-anchor seq=N hash=... -->`. Commit that `tasks.md`: Git becomes the trusted checkpoint,
and `verify_ledger` with that seq/hash detects a fully rewritten chain.

## Limitations

- The ledger is tamper-evident, not tamper-proof or immutable. Anchors outside the DB catch full rewrites.
- Hosted demo defaults to replay (recorded model responses); live Groq runs are capped per IP, per day and by KSI count.
- The auth demo includes one disclosed FIXTURE proposal from `LegacyAgent` (plaintext passwords on MongoDB,
  no LLM) so the rejection → revision flow is always visible; the revision itself comes from the model.
  Set `DEMO_FIXTURES=0` to disable. Benchmarks run without fixtures.
- Rules enforce selected, explicit constraints only; passing them does not prove code is correct or secure.
- Render free tier sleeps after 15 minutes idle; SQLite is reseeded on every boot.

## License and team

MIT. Struzon Technologies R&D — {{TEAM_NAMES}}.
