FROM node:20-alpine AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ .
RUN npm run build

FROM python:3.11-slim
WORKDIR /app
RUN useradd -m app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./backend
COPY demo/ ./demo
COPY .kiro/steering/ ./.kiro/steering/
COPY --from=web /web/dist ./backend/static
RUN chown -R app /app
ENV LLM_MODE=replay DEMO_SEED=1 DEMO_FIXED_CLOCK=1 DB_PATH=/app/grimoire.db PYTHONUNBUFFERED=1
USER app
CMD ["sh", "-c", "uvicorn backend.app:app --host 0.0.0.0 --port ${PORT:-8000}"]
