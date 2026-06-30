from __future__ import annotations

from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.database import get_session
from app.main import app
from app.storage.minio_client import MinioClient


@pytest.fixture
def mock_minio() -> dict[str, AsyncMock]:
    return {
        "list_objects": AsyncMock(return_value=[]),
        "presigned_url": AsyncMock(return_value="http://minio/test-url"),
        "copy_object": AsyncMock(),
        "object_exists": AsyncMock(return_value=True),
        "ensure_buckets": AsyncMock(),
        "upload": AsyncMock(),
        "download": AsyncMock(),
        "delete": AsyncMock(),
        "object_info": AsyncMock(return_value=None),
    }


@pytest_asyncio.fixture(autouse=True)
async def override_minio(mock_minio: dict[str, AsyncMock]) -> AsyncGenerator[None, None]:
    patchers = [patch.object(MinioClient, name, mock) for name, mock in mock_minio.items()]
    for p in patchers:
        p.start()
    yield
    for p in patchers:
        p.stop()


@pytest.fixture
def mock_session() -> AsyncMock:
    return AsyncMock()


@pytest_asyncio.fixture(autouse=True)
async def override_deps(mock_session: AsyncMock) -> AsyncGenerator[None, None]:
    async def _mock_get_session() -> AsyncGenerator[AsyncMock, None]:
        yield mock_session

    app.dependency_overrides[get_session] = _mock_get_session
    yield
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
