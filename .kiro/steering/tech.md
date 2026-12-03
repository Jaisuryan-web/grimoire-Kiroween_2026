# GRIMOIRE - tech steering

Backend: Python 3.11, FastAPI, Pydantic v2, uvicorn, sqlite3 (stdlib, no ORM),
openai SDK (OpenAI-compatible endpoints), mcp (MCPServer, stdio), python-dotenv.

Tests: pytest, hypothesis, httpx. Run: pytest -q backend/tests

Frontend: React 18 + Vite + TypeScript + Tailwind. No UI kit. No Redux. CSS animations only.

Palette: bg #090D0C, accent #86EFAC, secondary #A78BFA, error #EF4444.

Fonts: Inter (UI), JetBrains Mono (IDs, hashes).

Config: all settings from env (backend/config.py). Never hard-code keys or URLs.

LLM: LLM_MODE = local | cloud | replay (default replay). JSON-only responses,
validated with Pydantic, one retry, then reject the KSI.

Style: type hints, docstrings on public functions, logging not print,
explicit error handling, no bare except.

Security: validate all inputs; never execute LLM output; no secrets in repo.

Library allow-list for generated proposals (rule ARC-002):
fastapi, flask, django, sqlalchemy, psycopg, argon2-cffi, bcrypt, passlib, pyjwt,
slowapi, pydantic, boto3, python-multipart, pillow, clamd

Approved database for generated proposals (rule ARC-002): postgresql
