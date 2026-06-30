from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.schemas.backup import BackupJobListOut, BackupJobOut, BackupTriggerOut
from app.services.backup_service import get_backup_job, list_backup_jobs, trigger_backup

router = APIRouter(prefix="/backup", tags=["backup"])


@router.post("/trigger", response_model=BackupTriggerOut)
async def trigger_backup_route(
    session: Annotated[AsyncSession, Depends(get_session)] = None,  # type: ignore[assignment]
) -> BackupTriggerOut:
    job = await trigger_backup(session)
    return BackupTriggerOut(
        job_id=job.id,
        status="pending",
        message="Backup job created and queued",
    )


@router.get("/jobs", response_model=BackupJobListOut)
async def list_backup_jobs_route(
    limit: int = 20,
    offset: int = 0,
    session: Annotated[AsyncSession, Depends(get_session)] = None,  # type: ignore[assignment]
) -> BackupJobListOut:
    items, total = await list_backup_jobs(session, limit, offset)
    return BackupJobListOut(
        items=[BackupJobOut.model_validate(j) for j in items],
        total=total,
    )


@router.get("/jobs/{job_id}", response_model=BackupJobOut)
async def get_backup_job_route(
    job_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)] = None,  # type: ignore[assignment]
) -> BackupJobOut:
    job = await get_backup_job(session, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Backup job not found")
    return BackupJobOut.model_validate(job)
