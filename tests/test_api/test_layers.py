from __future__ import annotations

import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, call

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.models.dataset import Dataset
from app.models.enums import DatasetLayer


def _make_mock_dataset(
    *,
    dataset_id: uuid.UUID | None = None,
    layer: DatasetLayer = DatasetLayer.raw,
    minio_bucket: str = "raw",
    minio_prefix: str = "geo/GSE12345",
) -> MagicMock:
    ds = MagicMock(spec=Dataset)
    ds.id = dataset_id or uuid.uuid4()
    ds.name = "Test Dataset"
    ds.source = "geo"
    ds.external_id = "GSE12345"
    ds.layer = layer
    ds.minio_bucket = minio_bucket
    ds.minio_prefix = minio_prefix
    ds.file_count = 5
    ds.total_size = 1000
    ds.metadata_ = None
    ds.tags = ["cancer"]
    ds.created_at = datetime.now(UTC)
    ds.updated_at = datetime.now(UTC)
    return ds


@pytest.mark.asyncio
async def test_promote_dataset_success(
    mock_session: AsyncMock,
    mock_minio: dict[str, AsyncMock],
) -> None:
    ds = _make_mock_dataset(layer=DatasetLayer.raw, minio_bucket="raw")
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = ds
    mock_session.execute.return_value = mock_result
    mock_session.commit = AsyncMock()

    mock_minio["list_objects"].return_value = [
        {"object_name": "geo/GSE12345/file1.txt", "etag": "abc", "size": 100, "last_modified": ""},
    ]

    payload = {
        "dataset_id": str(ds.id),
        "target_layer": "processed",
        "notes": "Promoting to processed",
    }

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/layers/promote", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "completed"
    assert data["source_layer"] == "raw"
    assert data["target_layer"] == "processed"


@pytest.mark.asyncio
async def test_promote_dataset_not_found(mock_session: AsyncMock) -> None:
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_session.execute.return_value = mock_result

    payload = {"dataset_id": str(uuid.uuid4()), "target_layer": "processed"}

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/layers/promote", json=payload)

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_promote_dataset_invalid_transition(mock_session: AsyncMock) -> None:
    ds = _make_mock_dataset(layer=DatasetLayer.raw)
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = ds
    mock_session.execute.return_value = mock_result

    payload = {"dataset_id": str(ds.id), "target_layer": "curated"}

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/layers/promote", json=payload)

    assert response.status_code == 400
    assert "adjacent" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_promote_dataset_already_archive(mock_session: AsyncMock) -> None:
    ds = _make_mock_dataset(layer=DatasetLayer.archive)
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = ds
    mock_session.execute.return_value = mock_result

    payload = {"dataset_id": str(ds.id), "target_layer": "archive"}

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/layers/promote", json=payload)

    assert response.status_code == 400


@pytest.mark.asyncio
async def test_promote_dataset_copies_objects(
    mock_session: AsyncMock,
    mock_minio: dict[str, AsyncMock],
) -> None:
    ds = _make_mock_dataset(layer=DatasetLayer.raw)
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = ds
    mock_session.execute.return_value = mock_result
    mock_session.commit = AsyncMock()

    mock_minio["list_objects"].return_value = [
        {"object_name": "geo/GSE12345/f1.txt", "etag": "a", "size": 1, "last_modified": ""},
        {"object_name": "geo/GSE12345/f2.txt", "etag": "b", "size": 2, "last_modified": ""},
    ]

    payload = {"dataset_id": str(ds.id), "target_layer": "processed"}

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/layers/promote", json=payload)

    assert response.status_code == 200
    assert mock_minio["copy_object"].call_count == 2
    mock_minio["copy_object"].assert_has_calls(
        [
            call(
                source_bucket="raw",
                source_object="geo/GSE12345/f1.txt",
                dest_bucket="processed",
                dest_object="geo/GSE12345/f1.txt",
            ),
            call(
                source_bucket="raw",
                source_object="geo/GSE12345/f2.txt",
                dest_bucket="processed",
                dest_object="geo/GSE12345/f2.txt",
            ),
        ],
        any_order=True,
    )


@pytest.mark.asyncio
async def test_layer_history(mock_session: AsyncMock) -> None:
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = []
    mock_session.execute.return_value = mock_result

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/layers/history")

    assert response.status_code == 200
    assert response.json() == []
