from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.exceptions import NotFoundError
from app.schemas.provenance import ProvenanceGraphOut, ProvenanceOut
from app.services.provenance_service import get_provenance, get_provenance_graph

router = APIRouter(prefix="/provenance", tags=["provenance"])


@router.get("/{dataset_id}", response_model=list[ProvenanceOut])
async def get_provenance_route(
    dataset_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)] = None,  # type: ignore[assignment]
) -> list[ProvenanceOut]:
    items = await get_provenance(session, dataset_id)
    return [ProvenanceOut.model_validate(p) for p in items]


@router.get("/{dataset_id}/graph", response_model=ProvenanceGraphOut)
async def get_provenance_graph_route(
    dataset_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)] = None,  # type: ignore[assignment]
) -> ProvenanceGraphOut:
    try:
        result = await get_provenance_graph(session, dataset_id)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return ProvenanceGraphOut(**result)
