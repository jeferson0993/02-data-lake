from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import NotFoundError
from app.models.dataset import Dataset
from app.models.provenance import Provenance


async def get_provenance(session: AsyncSession, dataset_id: uuid.UUID) -> list[Provenance]:
    result = await session.execute(
        select(Provenance)
        .where(Provenance.dataset_id == dataset_id)
        .order_by(Provenance.created_at.asc())
    )
    return list(result.scalars().all())


async def get_provenance_graph(
    session: AsyncSession, dataset_id: uuid.UUID
) -> dict[str, list[dict[str, object]]]:
    dataset_result = await session.execute(select(Dataset).where(Dataset.id == dataset_id))
    dataset = dataset_result.scalar_one_or_none()
    if not dataset:
        raise NotFoundError("Dataset not found")

    provenance_result = await session.execute(
        select(Provenance)
        .where((Provenance.dataset_id == dataset_id) | (Provenance.source_dataset_id == dataset_id))
        .order_by(Provenance.created_at.asc())
    )
    records = list(provenance_result.scalars().all())

    node_ids: set[uuid.UUID] = {dataset_id}
    edges: list[dict[str, object]] = []
    for p in records:
        node_ids.add(p.dataset_id)
        if p.source_dataset_id:
            node_ids.add(p.source_dataset_id)
        edges.append(
            {
                "source": str(p.source_dataset_id or p.dataset_id),
                "target": str(p.dataset_id),
                "action": p.action,
                "layer_from": str(p.layer_from) if p.layer_from else None,
                "layer_to": str(p.layer_to) if p.layer_to else None,
            }
        )

    nodes_result = await session.execute(select(Dataset).where(Dataset.id.in_(node_ids)))
    nodes: list[dict[str, object]] = [
        {"id": str(d.id), "name": d.name, "layer": d.layer} for d in nodes_result.scalars().all()
    ]

    return {"nodes": nodes, "edges": edges}
