from __future__ import annotations

import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.models.backup import BackupJob
from app.models.enums import BackupStatus, BackupType


def _make_mock_job(
    *,
    job_id: uuid.UUID | None = None,
    status: BackupStatus = BackupStatus.pending,
    job_type: BackupType = BackupType.manual,
) -> MagicMock:
    j = MagicMock(spec=BackupJob)
    j.id = job_id or uuid.uuid4()
    j.type = job_type
    j.status = status
    j.target_path = "archive"
    j.total_size = None
    j.file_count = None
    j.error_message = None
    j.started_at = None
    j.completed_at = None
    j.created_at = datetime.now(UTC)
    return j


@pytest.mark.asyncio
async def test_trigger_backup(mock_session: AsyncMock) -> None:
    now = datetime.now(UTC)
    job_id = uuid.uuid4()

    def _add(obj: object) -> None:
        if isinstance(obj, BackupJob):
            obj.id = job_id
            obj.created_at = now

    mock_session.add = MagicMock(side_effect=_add)
    mock_session.commit = AsyncMock()
    mock_session.refresh = AsyncMock()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/backup/trigger")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "pending"
    assert "job_id" in data


@pytest.mark.asyncio
async def test_list_backup_jobs_empty(mock_session: AsyncMock) -> None:
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = []
    mock_session.scalar = AsyncMock(return_value=0)
    mock_session.execute = AsyncMock(return_value=mock_result)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/backup/jobs")

    assert response.status_code == 200
    data = response.json()
    assert data["items"] == []
    assert data["total"] == 0


@pytest.mark.asyncio
async def test_list_backup_jobs_with_results(mock_session: AsyncMock) -> None:
    job = _make_mock_job(status=BackupStatus.completed)
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [job]
    mock_session.scalar = AsyncMock(return_value=1)
    mock_session.execute = AsyncMock(return_value=mock_result)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/backup/jobs")

    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 1
    assert data["total"] == 1


@pytest.mark.asyncio
async def test_get_backup_job_found(mock_session: AsyncMock) -> None:
    job = _make_mock_job()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = job
    mock_session.execute.return_value = mock_result

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get(f"/backup/jobs/{job.id}")

    assert response.status_code == 200
    data = response.json()
    assert str(job.id) in str(data["id"])


@pytest.mark.asyncio
async def test_get_backup_job_not_found(mock_session: AsyncMock) -> None:
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_session.execute.return_value = mock_result

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get(f"/backup/jobs/{uuid.uuid4()}")

    assert response.status_code == 404
