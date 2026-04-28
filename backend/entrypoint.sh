#!/usr/bin/env bash
set -euo pipefail

echo "[entrypoint] Running migrations..."
alembic upgrade head || echo "[entrypoint] Alembic not yet initialized — skipping."

echo "[entrypoint] Starting API..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
