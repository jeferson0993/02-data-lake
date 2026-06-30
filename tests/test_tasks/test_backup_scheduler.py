from __future__ import annotations

from datetime import timedelta
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.models.enums import BackupStatus, BackupType
from app.tasks.backup_scheduler import (
    needs_backup,
    run_backup,
)


@pytest.mark.asyncio
async def test_needs_backup_true() -> None:
    mock_session = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_session.execute.return_value = mock_result

    result = await needs_backup(mock_session, BackupType.daily, timedelta(hours=25))
    assert result is True


@pytest.mark.asyncio
async def test_needs_backup_false() -> None:
    mock_session = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = MagicMock()
    mock_session.execute.return_value = mock_result

    result = await needs_backup(mock_session, BackupType.daily, timedelta(hours=25))
    assert result is False


@pytest.mark.asyncio
async def test_run_backup(mock_minio: dict[str, AsyncMock]) -> None:
    job = MagicMock()
    job.status = BackupStatus.pending

    mock_minio["list_objects"].side_effect = [
        [
            {"object_name": "f1.txt", "size": 100},
            {"object_name": "f2.txt", "size": 200},
        ],
        [],
        [],
    ]

    await run_backup(job)

    assert job.status == BackupStatus.completed
    assert job.total_size == 300
    assert job.file_count == 2


@pytest.mark.asyncio
async def test_run_backup_empty_buckets(mock_minio: dict[str, AsyncMock]) -> None:
    job = MagicMock()
    job.status = BackupStatus.pending

    mock_minio["list_objects"].return_value = []

    await run_backup(job)

    assert job.status == BackupStatus.completed
    assert job.total_size == 0
    assert job.file_count == 0


@pytest.mark.asyncio
async def test_run_backup_handles_bucket_error(mock_minio: dict[str, AsyncMock]) -> None:
    job = MagicMock()
    job.status = BackupStatus.pending

    mock_minio["list_objects"].side_effect = [
        [{"object_name": "f1.txt", "size": 100}],
        Exception("MinIO connection failed"),
        [],
    ]

    await run_backup(job)

    assert job.status == BackupStatus.completed
    assert job.file_count == 1
