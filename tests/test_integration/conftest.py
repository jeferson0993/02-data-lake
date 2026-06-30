from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import settings
from app.database import Base, get_session
from app.main import app
from app.storage.minio_client import MinioClient

INTEGRATION_MARK = pytest.mark.skipif(
    not hasattr(settings, "database_url") or "localhost" not in settings.database_url,
    reason="Integration tests require a running PostgreSQL and MinIO on localhost",
)


@pytest_asyncio.fixture
async def db_engine() -> AsyncGenerator:
    engine = create_async_engine(settings.database_url, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(db_engine) -> AsyncGenerator[AsyncSession, None]:
    session_factory = async_sessionmaker(db_engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_session():
        yield db_session

    app.dependency_overrides[get_session] = override_get_session
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def minio_client() -> AsyncGenerator[MinioClient, None]:
    mc = MinioClient()
    for bucket in settings.layers_buckets:
        try:
            await mc.ensure_bucket(bucket)
        except Exception:
            pytest.skip(f"MinIO not available for bucket {bucket}")
    yield mc


@pytest_asyncio.fixture
async def sample_dataset_id(client: AsyncClient) -> str:
    response = await client.post(
        "/catalog",
        json={
            "name": "Integration Test Dataset",
            "source": "upload",
            "external_id": "INT-TEST-001",
            "layer": "raw",
            "minio_bucket": "raw",
            "minio_prefix": "integration-test",
            "file_count": 0,
            "total_size": 0,
            "metadata_": {"source": "test", "date": "2026-01-01", "version": "v1"},
            "tags": ["integration"],
        },
    )
    assert response.status_code == 201
    return response.json()["id"]
