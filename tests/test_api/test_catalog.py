from __future__ import annotations

import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.models.dataset import Dataset
from app.models.enums import DatasetLayer, SourceType


def _make_mock_dataset(
    *,
    dataset_id: uuid.UUID | None = None,
    name: str = "Test Dataset",
    source: SourceType = SourceType.geo,
    external_id: str = "GSE12345",
    layer: DatasetLayer = DatasetLayer.raw,
    minio_bucket: str = "raw",
    minio_prefix: str = "geo/GSE12345",
    file_count: int = 5,
    total_size: int | None = 1000,
) -> MagicMock:
    ds = MagicMock(spec=Dataset)
    ds.id = dataset_id or uuid.uuid4()
    ds.name = name
    ds.source = source
    ds.external_id = external_id
    ds.layer = layer
    ds.minio_bucket = minio_bucket
    ds.minio_prefix = minio_prefix
    ds.file_count = file_count
    ds.total_size = total_size
    ds.metadata_ = None
    ds.tags = ["cancer", "geo"]
    ds.created_at = datetime.now(UTC)
    ds.updated_at = datetime.now(UTC)
    return ds


def _setup_list(mock_session: AsyncMock, datasets: list[MagicMock]) -> None:
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = datasets
    mock_session.scalar = AsyncMock(return_value=len(datasets))
    mock_session.execute = AsyncMock(return_value=mock_result)


@pytest.mark.asyncio
async def test_list_datasets_empty(mock_session: AsyncMock) -> None:
    _setup_list(mock_session, [])

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/catalog")

    assert response.status_code == 200
    data = response.json()
    assert data["items"] == []
    assert data["total"] == 0


@pytest.mark.asyncio
async def test_list_datasets_with_results(mock_session: AsyncMock) -> None:
    ds = _make_mock_dataset()
    _setup_list(mock_session, [ds])

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/catalog")

    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 1
    assert data["total"] == 1


@pytest.mark.asyncio
async def test_list_datasets_with_filters(mock_session: AsyncMock) -> None:
    ds = _make_mock_dataset(layer=DatasetLayer.processed, source=SourceType.ncbi_gene)
    _setup_list(mock_session, [ds])

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/catalog?layer=processed&source=ncbi_gene&q=test&tags=cancer")

    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 1
    assert data["items"][0]["source"] == "ncbi_gene"


@pytest.mark.asyncio
async def test_get_dataset_found(mock_session: AsyncMock) -> None:
    ds = _make_mock_dataset()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = ds
    mock_session.execute.return_value = mock_result

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get(f"/catalog/{ds.id}")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == str(ds.id)
    assert data["name"] == "Test Dataset"


@pytest.mark.asyncio
async def test_get_dataset_not_found(mock_session: AsyncMock) -> None:
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_session.execute.return_value = mock_result

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get(f"/catalog/{uuid.uuid4()}")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_list_dataset_files(
    mock_session: AsyncMock,
    mock_minio: dict[str, AsyncMock],
) -> None:
    ds = _make_mock_dataset()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = ds
    mock_session.execute.return_value = mock_result

    mock_minio["list_objects"].return_value = [
        {"object_name": "f1.txt", "etag": "abc", "size": 100, "last_modified": ""},
        {"object_name": "f2.txt", "etag": "def", "size": 200, "last_modified": ""},
    ]

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get(f"/catalog/{ds.id}/files")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert data[0]["object_name"] == "f1.txt"


@pytest.mark.asyncio
async def test_create_dataset(mock_session: AsyncMock) -> None:
    now = datetime.now(UTC)
    ds_id = uuid.uuid4()

    def _add(obj: object) -> None:
        if isinstance(obj, Dataset):
            obj.id = ds_id
            obj.file_count = 0
            obj.created_at = now
            obj.updated_at = now

    mock_session.add = MagicMock(side_effect=_add)
    mock_session.commit = AsyncMock()
    mock_session.refresh = AsyncMock()

    payload = {
        "name": "New Dataset",
        "source": "geo",
        "external_id": "GSE99999",
        "layer": "raw",
        "minio_bucket": "raw",
        "minio_prefix": "geo/GSE99999",
        "tags": ["rna-seq"],
    }

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/catalog", json=payload)

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "New Dataset"
    assert data["source"] == "geo"


@pytest.mark.asyncio
async def test_download_file(mock_session: AsyncMock) -> None:
    ds = _make_mock_dataset()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = ds
    mock_session.execute.return_value = mock_result

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get(f"/catalog/{ds.id}/download/test.txt")

    assert response.status_code == 200
    data = response.json()
    assert data["url"] == "http://minio/test-url"


@pytest.mark.asyncio
async def test_download_file_dataset_not_found(mock_session: AsyncMock) -> None:
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_session.execute.return_value = mock_result

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get(f"/catalog/{uuid.uuid4()}/download/test.txt")

    assert response.status_code == 404
