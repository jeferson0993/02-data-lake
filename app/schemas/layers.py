from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import DatasetLayer


class PromoteRequest(BaseModel):
    dataset_id: uuid.UUID
    target_layer: DatasetLayer
    notes: str | None = None


class PromoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    dataset_id: uuid.UUID
    source_layer: DatasetLayer
    target_layer: DatasetLayer
    status: str
    message: str


class LayerHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    dataset_id: uuid.UUID
    action: str
    layer_from: DatasetLayer | None = None
    layer_to: DatasetLayer | None = None
    parameters: dict[str, object] | None = None
    created_at: datetime
