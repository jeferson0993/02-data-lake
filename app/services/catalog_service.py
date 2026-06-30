from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import ForbiddenError, NotFoundError
from app.models.dataset import Dataset
from app.models.enums import DatasetLayer
from app.schemas.catalog import DatasetCreate, DatasetStats
from app.storage.minio_client import MinioClient, ObjectInfo


async def list_datasets(
    session: AsyncSession,
    layer: DatasetLayer | None = None,
    source: str | None = None,
    q: str | None = None,
    tags: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[Dataset], int]:
    query = select(Dataset)

    if layer:
        query = query.where(Dataset.layer == layer)
    if source:
        query = query.where(Dataset.source == source)
    if q:
        query = query.where(Dataset.name.ilike(f"%{q}%"))
    if tags:
        tag_list = [t.strip() for t in tags.split(",") if t.strip()]
        if tag_list:
            query = query.where(Dataset.tags.overlap(tag_list))

    count_query = select(func.count()).select_from(query.subquery())
    total = await session.scalar(count_query) or 0

    query = query.order_by(Dataset.updated_at.desc()).offset(offset).limit(limit)
    result = await session.execute(query)
    items = list(result.scalars().all())
    return items, total


async def get_dataset(session: AsyncSession, dataset_id: uuid.UUID) -> Dataset | None:
    result = await session.execute(select(Dataset).where(Dataset.id == dataset_id))
    return result.scalar_one_or_none()


async def create_dataset(session: AsyncSession, data: DatasetCreate) -> Dataset:
    dataset = Dataset(**data.model_dump())
    session.add(dataset)
    await session.commit()
    await session.refresh(dataset)
    return dataset


async def delete_dataset(session: AsyncSession, dataset_id: uuid.UUID) -> Dataset:
    result = await session.execute(select(Dataset).where(Dataset.id == dataset_id))
    dataset = result.scalar_one_or_none()
    if dataset is None:
        raise NotFoundError("Dataset not found")
    if dataset.layer == DatasetLayer.raw:
        raise ForbiddenError("Cannot delete datasets in 'raw' layer. Raw data is immutable.")
    await session.delete(dataset)
    await session.commit()
    return dataset


async def get_dataset_files(
    session: AsyncSession, dataset_id: uuid.UUID
) -> tuple[Dataset, list[ObjectInfo]]:
    dataset = await get_dataset(session, dataset_id)
    if dataset is None:
        raise NotFoundError("Dataset not found")
    mc = MinioClient()
    objects = await mc.list_objects(dataset.minio_bucket, prefix=dataset.minio_prefix)
    return dataset, objects


async def get_download_url(session: AsyncSession, dataset_id: uuid.UUID, filename: str) -> str:
    dataset = await get_dataset(session, dataset_id)
    if dataset is None:
        raise NotFoundError("Dataset not found")
    mc = MinioClient()
    object_name = f"{dataset.minio_prefix}/{filename}" if dataset.minio_prefix else filename
    return await mc.presigned_url(dataset.minio_bucket, object_name)


async def get_stats(session: AsyncSession) -> DatasetStats:
    layers_query = select(Dataset.layer, func.count()).group_by(Dataset.layer)
    layers_result = await session.execute(layers_query)
    datasets_per_layer = {str(k): v for k, v in layers_result.all()}

    source_query = select(Dataset.source, func.coalesce(func.sum(Dataset.total_size), 0)).group_by(
        Dataset.source
    )
    source_result = await session.execute(source_query)
    storage_per_source = {str(k): v for k, v in source_result.all()}

    return DatasetStats(
        datasets_per_layer=datasets_per_layer,
        storage_per_source=storage_per_source,
    )
