from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import BigInteger, Text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.database import Base
from app.models.enums import DatasetLayer, SourceType


class Dataset(Base):
    __tablename__ = "datasets"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(nullable=False)
    source: Mapped[SourceType] = mapped_column(
        SAEnum(SourceType, name="sourcetype"), nullable=False
    )
    external_id: Mapped[str] = mapped_column(nullable=False)
    layer: Mapped[DatasetLayer] = mapped_column(
        SAEnum(DatasetLayer, name="datasetlayer"),
        nullable=False,
        default=DatasetLayer.raw,
    )
    minio_bucket: Mapped[str] = mapped_column(nullable=False)
    minio_prefix: Mapped[str] = mapped_column(nullable=False)
    file_count: Mapped[int] = mapped_column(default=0)
    total_size: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    metadata_: Mapped[dict[str, object] | None] = mapped_column(JSONB, nullable=True, default=dict)
    tags: Mapped[list[str] | None] = mapped_column(ARRAY(Text), nullable=True, default=list)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now(), nullable=False
    )
