from __future__ import annotations

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import UTC, datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator

from app.api.backup import router as backup_router
from app.api.catalog import router as catalog_router
from app.api.layers import router as layers_router
from app.api.provenance import router as provenance_router
from app.config import settings
from app.database import async_session
from app.storage.minio_client import MinioClient

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S%z",
    )
    logger.info("Starting Biomedical Data Lake")

    mc = MinioClient()
    await mc.ensure_buckets()
    for bucket in settings.layers_buckets:
        logger.info("MinIO bucket '%s' ensured", bucket)

    yield

    logger.info("Shutting down Biomedical Data Lake")


origins = [
    f"https://{settings.domain}",
    "http://localhost:5173",
    "http://localhost:8000",
    "http://localhost:8002",
]

app = FastAPI(
    title="Biomedical Data Lake",
    description="Catalog, governance, and visualization API for the Biomedical Data Lake",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(catalog_router)
app.include_router(layers_router)
app.include_router(provenance_router)
app.include_router(backup_router)

Instrumentator().instrument(app).expose(app)


@app.get("/health")
async def health() -> dict[str, object]:
    sub_checks: dict[str, str] = {}
    status = "ok"

    try:
        async with async_session() as session:
            from sqlalchemy import text

            await session.execute(text("SELECT 1"))
        sub_checks["database"] = "ok"
    except Exception as exc:
        sub_checks["database"] = f"error: {exc}"
        status = "degraded"

    try:
        mc = MinioClient()
        for bucket in settings.layers_buckets:
            exists = await mc.object_exists(bucket, "health-check-probe")
            if not exists:
                pass
        sub_checks["minio"] = "ok"
    except Exception as exc:
        sub_checks["minio"] = f"error: {exc}"
        status = "degraded"

    return {
        "status": status,
        "timestamp": datetime.now(UTC).isoformat(),
        "checks": sub_checks,
    }
