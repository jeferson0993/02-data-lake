from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.backup import BackupJob
from app.models.enums import BackupStatus, BackupType


async def trigger_backup(session: AsyncSession) -> BackupJob:
    job = BackupJob(
        type=BackupType.manual,
        status=BackupStatus.pending,
        target_path="archive",
    )
    session.add(job)
    await session.commit()
    await session.refresh(job)
    return job


async def list_backup_jobs(
    session: AsyncSession, limit: int = 20, offset: int = 0
) -> tuple[list[BackupJob], int]:
    count_query = select(func.count()).select_from(select(BackupJob).subquery())
    total = await session.scalar(count_query) or 0

    result = await session.execute(
        select(BackupJob).order_by(BackupJob.created_at.desc()).offset(offset).limit(limit)
    )
    items = list(result.scalars().all())
    return items, total


async def get_backup_job(session: AsyncSession, job_id: uuid.UUID) -> BackupJob | None:
    result = await session.execute(select(BackupJob).where(BackupJob.id == job_id))
    return result.scalar_one_or_none()
