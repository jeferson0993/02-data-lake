from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import BigInteger, Text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.database import Base
from app.models.enums import BackupStatus, BackupType


class BackupJob(Base):
    __tablename__ = "backup_jobs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    type: Mapped[BackupType] = mapped_column(SAEnum(BackupType, name="backuptype"), nullable=False)
    status: Mapped[BackupStatus] = mapped_column(
        SAEnum(BackupStatus, name="backupstatus"),
        nullable=False,
        default=BackupStatus.pending,
    )
    target_path: Mapped[str] = mapped_column(nullable=False)
    total_size: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    file_count: Mapped[int | None] = mapped_column(nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now(), nullable=False)
