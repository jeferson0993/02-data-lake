from __future__ import annotations

import uuid
from datetime import UTC, datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import DatasetLayer, SourceType

REQUIRED_METADATA_KEYS = {"source", "date", "version"}


class DatasetCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=256)
    source: SourceType
    external_id: str = Field(..., min_length=1, max_length=128)
    layer: DatasetLayer = DatasetLayer.raw
    minio_bucket: str
    minio_prefix: str
    metadata_: dict[str, object] | None = None
    tags: list[str] | None = None

    @model_validator(mode="after")
    def _ensure_metadata(self) -> DatasetCreate:
        if self.metadata_ is None:
            self.metadata_ = {}
        if "source" not in self.metadata_:
            self.metadata_["source"] = str(self.source)
        if "date" not in self.metadata_:
            self.metadata_["date"] = datetime.now(UTC).date().isoformat()
        if "version" not in self.metadata_:
            self.metadata_["version"] = "v1"
        return self


class DatasetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    source: SourceType
    external_id: str
    layer: DatasetLayer
    minio_bucket: str
    minio_prefix: str
    file_count: int
    total_size: int | None = None
    metadata_: dict[str, object] | None = None
    tags: list[str] | None = None
    created_at: datetime
    updated_at: datetime


class DatasetListOut(BaseModel):
    items: list[DatasetOut]
    total: int


class DatasetStats(BaseModel):
    datasets_per_layer: dict[str, int]
    storage_per_source: dict[str, int]


class DatasetFileOut(BaseModel):
    object_name: str
    etag: str | None = None
    size: int | None = None
    last_modified: str | None = None
