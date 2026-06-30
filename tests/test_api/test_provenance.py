from __future__ import annotations

import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.models.dataset import Dataset
from app.models.enums import DatasetLayer, ProvenanceAction
from app.models.provenance import Provenance


def _make_mock_provenance(
    *,
    dataset_id: uuid.UUID,
    provenance_id: uuid.UUID | None = None,
    action: ProvenanceAction = ProvenanceAction.promotion,
    layer_from: DatasetLayer | None = DatasetLayer.raw,
    layer_to: DatasetLayer | None = DatasetLayer.processed,
) -> MagicMock:
    p = MagicMock(spec=Provenance)
    p.id = provenance_id or uuid.uuid4()
    p.dataset_id = dataset_id
    p.source_dataset_id = None
    p.action = action
    p.layer_from = layer_from
    p.layer_to = layer_to
    p.parameters = None
    p.created_at = datetime.now(UTC)
    return p


def _make_mock_dataset(dataset_id: uuid.UUID | None = None) -> MagicMock:
    ds = MagicMock(spec=Dataset)
    ds.id = dataset_id or uuid.uuid4()
    ds.name = "Test Dataset"
    ds.layer = DatasetLayer.processed
    return ds


def _setup_provenance_scenarios(
    mock_session: AsyncMock,
    *,
    dataset_id: uuid.UUID | None = None,
    found: bool = True,
) -> MagicMock:
    ds = _make_mock_dataset(dataset_id) if found else None

    def execute_side_effect(*_: object, **__: object) -> MagicMock:
        mock = MagicMock()
        if not found:
            mock.scalar_one_or_none.return_value = None
            mock.scalars.return_value.all.return_value = []
        else:
            mock.scalar_one_or_none.return_value = ds
            mock.scalars.return_value.all.return_value = [
                _make_mock_provenance(dataset_id=ds.id),
            ]
        return mock

    mock_session.execute = AsyncMock(side_effect=execute_side_effect)
    return mock_session


@pytest.mark.asyncio
async def test_get_provenance_found(mock_session: AsyncMock) -> None:
    dataset_id = uuid.uuid4()
    _setup_provenance_scenarios(mock_session, dataset_id=dataset_id, found=True)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get(f"/provenance/{dataset_id}")

    assert response.status_code == 200
    assert len(response.json()) >= 1


@pytest.mark.asyncio
async def test_get_provenance_graph_found(mock_session: AsyncMock) -> None:
    dataset_id = uuid.uuid4()

    ds = _make_mock_dataset(dataset_id)
    ds_result = MagicMock()
    ds_result.scalar_one_or_none.return_value = ds

    prov = _make_mock_provenance(dataset_id=dataset_id)
    prov_result = MagicMock()
    prov_result.scalars.return_value.all.return_value = [prov]

    nodes_result = MagicMock()
    nodes_result.scalars.return_value.all.return_value = [ds]

    mock_session.execute = AsyncMock(side_effect=[ds_result, prov_result, nodes_result])

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get(f"/provenance/{dataset_id}/graph")

    assert response.status_code == 200
    data = response.json()
    assert "nodes" in data
    assert "edges" in data
    assert len(data["nodes"]) >= 1


@pytest.mark.asyncio
async def test_get_provenance_not_found(mock_session: AsyncMock) -> None:
    dataset_id = uuid.uuid4()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_session.execute.return_value = mock_result

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get(f"/provenance/{dataset_id}")

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_get_provenance_graph_not_found(mock_session: AsyncMock) -> None:
    dataset_id = uuid.uuid4()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_session.execute.return_value = mock_result

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get(f"/provenance/{dataset_id}/graph")

    assert response.status_code == 404
