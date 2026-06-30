from __future__ import annotations

import pytest
from httpx import AsyncClient

from tests.test_integration.conftest import INTEGRATION_MARK


@INTEGRATION_MARK
@pytest.mark.asyncio
async def test_create_and_list_dataset(client: AsyncClient) -> None:
    resp = await client.post(
        "/catalog",
        json={
            "name": "Integration Dataset",
            "source": "upload",
            "external_id": "INT-001",
            "layer": "raw",
            "minio_bucket": "raw",
            "minio_prefix": "int/001",
            "file_count": 5,
            "total_size": 1024,
            "metadata_": {"source": "test", "date": "2026-06-01", "version": "v1"},
            "tags": ["test"],
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "Integration Dataset"
    assert data["layer"] == "raw"
    assert data["metadata_"]["source"] == "test"

    dataset_id = data["id"]

    resp = await client.get("/catalog")
    assert resp.status_code == 200
    assert resp.json()["total"] >= 1

    resp = await client.get(f"/catalog/{dataset_id}")
    assert resp.status_code == 200
    assert resp.json()["id"] == dataset_id


@INTEGRATION_MARK
@pytest.mark.asyncio
async def test_delete_protects_raw(client: AsyncClient, sample_dataset_id: str) -> None:
    resp = await client.delete(f"/catalog/{sample_dataset_id}")
    assert resp.status_code == 403
    assert "immutable" in resp.json()["detail"].lower()


@INTEGRATION_MARK
@pytest.mark.asyncio
async def test_delete_non_raw(client: AsyncClient) -> None:
    resp = await client.post(
        "/catalog",
        json={
            "name": "Deletable Dataset",
            "source": "upload",
            "external_id": "INT-DEL-001",
            "layer": "processed",
            "minio_bucket": "processed",
            "minio_prefix": "del/001",
            "file_count": 0,
            "total_size": 0,
            "metadata_": {"source": "test", "date": "2026-06-01", "version": "v1"},
        },
    )
    dataset_id = resp.json()["id"]

    resp = await client.delete(f"/catalog/{dataset_id}")
    assert resp.status_code == 204


@INTEGRATION_MARK
@pytest.mark.asyncio
async def test_metadata_auto_fill(client: AsyncClient) -> None:
    resp = await client.post(
        "/catalog",
        json={
            "name": "Auto Metadata",
            "source": "upload",
            "external_id": "INT-META-001",
            "layer": "raw",
            "minio_bucket": "raw",
            "minio_prefix": "meta/001",
            "file_count": 0,
            "total_size": 0,
            "metadata_": {"source": "test"},
        },
    )
    assert resp.status_code == 201
    meta = resp.json()["metadata_"]
    assert meta["version"] == "v1"
    assert "date" in meta
