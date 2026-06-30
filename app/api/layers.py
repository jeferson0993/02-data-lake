from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.exceptions import NotFoundError, ServiceError
from app.schemas.layers import LayerHistoryOut, PromoteOut, PromoteRequest
from app.services.layer_service import get_layer_history, promote_dataset

router = APIRouter(prefix="/layers", tags=["layers"])


@router.post("/promote", response_model=PromoteOut)
async def promote_dataset_route(
    data: PromoteRequest,
    session: Annotated[AsyncSession, Depends(get_session)] = None,  # type: ignore[assignment]
) -> PromoteOut:
    try:
        result = await promote_dataset(session, data)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ServiceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return PromoteOut.model_validate(result)


@router.get("/history", response_model=list[LayerHistoryOut])
async def layer_history_route(
    session: Annotated[AsyncSession, Depends(get_session)] = None,  # type: ignore[assignment]
) -> list[LayerHistoryOut]:
    items = await get_layer_history(session)
    return [LayerHistoryOut.model_validate(p) for p in items]
