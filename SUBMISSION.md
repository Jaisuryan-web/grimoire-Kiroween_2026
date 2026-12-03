# GRIMOIRE — submission kit

## 1. Inputs still needed from you

| # | Input | Why | Where it goes |
|---|-------|-----|---------------|
| 1 | **Groq API key** (free, console.groq.com) **or** a working Ollama | Records the genuine replay cache, anchors and benchmark. Without it the hosted demo shows only the L0 requirements. | `.env` locally (`GROQ_API_KEY=`), Render dashboard env var. Never commit it. |
| 2 | Ollama restart (optional) | Local server on :11434 accepts connections but does not answer. `qwen3:8b` is installed. | Quit Ollama from the tray, start it again, then `ollama list`. |
| 3 | Public GitHub repo URL | Contest needs a public repo with an open-source license. | `git remote add origin <url>`; README `{{REPO_URL}}` |
| 4 | Render account (free) | Hosted demo URL. | New → Blueprint → this repo (uses `render.yaml`) |
| 5 | Demo video URL (YouTube/Vimeo, < 3 min) | Submission requirement. | README `{{VIDEO_URL}}`, submission form |
| 6 | Team names | README and form. | README `{{TEAM_NAMES}}` |
| 7 | Contest rules confirmation | Plan required "built only in Kiro IDE"; this build used Claude Code. Also confirm external API keys at runtime are allowed. | If keys are not allowed: `LIVE_ENABLED=0`, record with Ollama. |

## 2. Steps, in order

```powershell
# 1. record genuine model output (Groq key in .env)
$env:LLM_MODE="cloud"; $env:RECORD="1"
.venv\Scripts\python -m backend.cli run --spec auth
.venv\Scripts\python -m backend.cli run --spec upload
$env:RECORD="0"

# 2. write demo/anchors.json from the recorded cache
$env:LLM_MODE="replay"; .venv\Scripts\python -m backend.cli anchors

# 3. measured benchmark (about 2 x 3 runs; uses Groq quota)
$env:LLM_MODE="cloud"; .venv\Scripts\python -m backend.cli benchmark --spec auth --runs 3

# 4. tests (the anchor test now runs instead of skipping)
$env:LLM_MODE="replay"; .venv\Scripts\python -m pytest -q backend/tests
```

Then: fill README placeholders from `demo/benchmark.json`, `git init`, commit, push, deploy on Render,
set `GROQ_API_KEY` in Render, open `/health` then `/`, test Verify, Simulate tamper, Forge chain and one Live run.

With Ollama instead of Groq: use `$env:LLM_MODE="local"` and set `LLM_MODEL` in `.env` to an installed model.

## 3. Submission form text

- **Project name:** GRIMOIRE
- **Category:** Resurrection
- **Tagline:** Ancient Intelligence. Modern Agents.
- **Pitch:** GRIMOIRE resurrects the 1976 Hearsay-II blackboard architecture for modern AI coding agents.
  Specialized knowledge sources write to one shared blackboard, a focus-of-control scheduler decides who acts
  next, deterministic rules verify every decision, and a QLDB-inspired hash chain anchored in Git makes the
  collaboration tamper-evident. It plugs into IDE agents over MCP to turn specs into verified plans.
- **Repo:** {{REPO_URL}} · **Demo:** {{DEMO_URL}} · **Video:** {{VIDEO_URL}}

## 4. Video script (under 3 minutes)

| Time | Scene |
|------|-------|
| 0:00–0:20 | Hearsay-II 1976 diagram → GRIMOIRE screen. "Same problem, 50 years later." |
| 0:20–0:35 | Problem: agents conflict, hallucinate, drift from spec, leave no trace. |
| 0:35–0:55 | MCP from the IDE chat: `import_spec` on the auth spec; four L0 cards appear. |
| 0:55–1:10 | Live run (Groq) with the LIVE badge: one genuine Architect/Developer step. |
| 1:10–1:50 | Replay: FIXTURE plaintext/MongoDB proposal → SEC-001 + ARC-002 FAIL → Developer revision (argon2, PostgreSQL) accepted. Point at KSI, agenda, priority. |
| 1:50–2:15 | Verify ✓ → Simulate tamper (chain red from broken seq) → Forge chain (recomputes, anchor mismatch). |
| 2:15–2:40 | `get_verified_plan` writes tasks.md with rule evidence and the anchor; benchmark strip. |
| 2:40–2:55 | Steering files, rules.md as rule source, URL and repo. |

## 5. Final checklist

- [ ] Replay cache, anchors.json, benchmark.json recorded and committed
- [ ] `pytest -q backend/tests` green (anchor test not skipped)
- [ ] `.env` not committed (`git status` must not list it)
- [ ] README placeholders filled; screenshots added
- [ ] Render deploy works after a cold start; one live run succeeds
- [ ] Video uploaded, link tested
- [ ] Submitted at least 2 hours before the deadline
