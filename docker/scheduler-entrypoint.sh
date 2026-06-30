#!/usr/bin/env bash
set -euo pipefail

echo "Running database migrations..."
uv run alembic upgrade head

echo "Starting backup scheduler..."
exec uv run python -m app.tasks.backup_scheduler
