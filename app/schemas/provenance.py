from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import DatasetLayer, ProvenanceAction


class ProvenanceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    dataset_id: uuid.UUID
    source_dataset_id: uuid.UUID | None = None
    action: ProvenanceAction
    layer_from: DatasetLayer | None = None
    layer_to: DatasetLayer | None = None
    parameters: dict[str, object] | None = None
    created_at: datetime


class ProvenanceGraphOut(BaseModel):
    nodes: list[dict[str, object]]
    edges: list[dict[str, object]]
