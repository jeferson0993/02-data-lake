from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import BackupStatus, BackupType


class BackupTriggerOut(BaseModel):
    job_id: uuid.UUID
    status: str
    message: str


class BackupJobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    type: BackupType
    status: BackupStatus
    target_path: str
    total_size: int | None = None
    file_count: int | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error_message: str | None = None
    created_at: datetime


class BackupJobListOut(BaseModel):
    items: list[BackupJobOut]
    total: int
