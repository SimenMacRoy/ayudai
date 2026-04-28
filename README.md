# AyudAI

B2B SaaS that automates internal operational reporting for SMEs.
Upload CSV/Excel → AyudAI computes metrics, generates an AI-assisted executive
summary, renders a PDF, and (optionally) emails it on a schedule.

## Stack

- **Backend:** Python 3.11, FastAPI, SQLAlchemy 2.x, Alembic, Pydantic v2
- **Worker:** Celery + Redis
- **DB:** PostgreSQL 16
- **Frontend:** Next.js 14 (App Router) + TypeScript + Tailwind
- **AI:** Pluggable LLM client (OpenAI by default)
- **PDF:** WeasyPrint
- **Auth:** Email + password, JWT (access + rotating refresh)

## Repo layout

```
backend/    FastAPI service + Celery worker
frontend/   Next.js app
docker-compose.yml
```

## Quick start (dev)

```powershell
copy backend\.env.example backend\.env
copy frontend\.env.local.example frontend\.env.local
docker compose up --build
```

- API:      http://localhost:8000/docs
- Frontend: http://localhost:3000

First-time DB setup runs Alembic migrations automatically (see `backend/entrypoint.sh`).

## Environments & secrets

All secrets are read from environment variables via `pydantic-settings`.
Never commit `.env` files. `.env.example` files document required keys.

## Security defaults

- bcrypt password hashing
- JWT access (15 min) + refresh (7 d, hashed at rest, rotated on use)
- Strict tenant isolation: every query is scoped by `organization_id` via FastAPI deps
- Upload validation: extension + MIME + size cap (25 MB) + UUID-renamed storage
- CORS restricted to `FRONTEND_ORIGIN`
- Rate-limited auth endpoints (slowapi)
- Structured JSON logs (structlog) with request IDs
- AI never receives raw rows — only schema + pre-computed metrics

## Deploy notes

- Build images: `docker compose build`
- Run migrations: `docker compose run --rm backend alembic upgrade head`
- Behind a reverse proxy (Caddy/Nginx) terminate TLS, forward to `backend:8000` and `frontend:3000`
- Set strong `SECRET_KEY`, real `SMTP_*`, real `OPENAI_API_KEY`, restrict `CORS_ORIGINS`

## Scripts

- `backend/`: `uvicorn app.main:app --reload`, `celery -A app.workers.celery_app worker -l info`, `alembic upgrade head`
- `frontend/`: `npm run dev`, `npm run build`, `npm start`
