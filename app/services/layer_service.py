from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import NotFoundError, ServiceError
from app.models.dataset import Dataset
from app.models.enums import DatasetLayer, ProvenanceAction
from app.models.provenance import Provenance
from app.schemas.layers import PromoteRequest
from app.storage.minio_client import MinioClient

_LAYER_ORDER = [
    DatasetLayer.raw,
    DatasetLayer.processed,
    DatasetLayer.curated,
    DatasetLayer.archive,
]


async def promote_dataset(session: AsyncSession, data: PromoteRequest) -> dict[str, object]:
    result = await session.execute(select(Dataset).where(Dataset.id == data.dataset_id))
    dataset = result.scalar_one_or_none()
    if not dataset:
        raise NotFoundError("Dataset not found")

    current_idx = _LAYER_ORDER.index(dataset.layer)
    target_idx = _LAYER_ORDER.index(data.target_layer)

    if target_idx != current_idx + 1:
        raise ServiceError(
            f"Cannot promote from {dataset.layer} to {data.target_layer}. "
            f"Only adjacent promotion is allowed ({dataset.layer} -> "
            f"{_LAYER_ORDER[current_idx + 1] if current_idx + 1 < len(_LAYER_ORDER) else 'none'})"
        )

    mc = MinioClient()
    objects = await mc.list_objects(dataset.minio_bucket, prefix=dataset.minio_prefix)
    for obj in objects:
        await mc.copy_object(
            source_bucket=dataset.minio_bucket,
            source_object=obj["object_name"],
            dest_bucket=data.target_layer,
            dest_object=f"{dataset.minio_prefix}/{obj['object_name'].split('/')[-1]}",
        )

    old_layer = dataset.layer
    dataset.layer = data.target_layer
    dataset.minio_bucket = data.target_layer

    provenance = Provenance(
        dataset_id=dataset.id,
        action=ProvenanceAction.promotion,
        layer_from=old_layer,
        layer_to=data.target_layer,
        parameters={"notes": data.notes} if data.notes else None,
    )
    session.add(provenance)
    await session.commit()

    return {
        "id": dataset.id,
        "dataset_id": dataset.id,
        "source_layer": old_layer,
        "target_layer": data.target_layer,
        "status": "completed",
        "message": f"Dataset promoted from {old_layer} to {data.target_layer}",
    }


async def get_layer_history(session: AsyncSession) -> list[Provenance]:
    result = await session.execute(
        select(Provenance)
        .where(Provenance.action == ProvenanceAction.promotion)
        .order_by(Provenance.created_at.desc())
    )
    return list(result.scalars().all())
