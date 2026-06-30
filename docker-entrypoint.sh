#!/usr/bin/env bash
set -euo pipefail

echo "Running database migrations..."
uv run alembic upgrade head

echo "Starting application..."
exec uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --root-path /api/lake
