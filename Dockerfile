FROM python:3.12-slim

RUN pip install uv --no-cache-dir

WORKDIR /app

COPY pyproject.toml .
RUN uv sync --no-dev --no-cache --no-install-project

COPY app/ /app/app/
COPY alembic.ini .
COPY alembic/ /app/alembic/
COPY docker-entrypoint.sh /
COPY docker/scheduler-entrypoint.sh /docker-scheduler-entrypoint.sh
RUN chmod +x /docker-entrypoint.sh /docker-scheduler-entrypoint.sh
RUN uv sync --no-dev --no-cache

EXPOSE 8000

ENTRYPOINT ["/docker-entrypoint.sh"]
