from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Enum as SAEnum
from sqlalchemy import ForeignKey
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.database import Base
from app.models.enums import DatasetLayer, ProvenanceAction


class Provenance(Base):
    __tablename__ = "provenance"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_dataset_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("datasets.id", ondelete="SET NULL"),
        nullable=True,
    )
    action: Mapped[ProvenanceAction] = mapped_column(
        SAEnum(ProvenanceAction, name="provenanceaction"), nullable=False
    )
    layer_from: Mapped[DatasetLayer | None] = mapped_column(
        SAEnum(DatasetLayer, name="datasetlayer"), nullable=True
    )
    layer_to: Mapped[DatasetLayer | None] = mapped_column(
        SAEnum(DatasetLayer, name="datasetlayer"), nullable=True
    )
    parameters: Mapped[dict[str, object] | None] = mapped_column(JSONB, nullable=True, default=dict)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now(), nullable=False)
