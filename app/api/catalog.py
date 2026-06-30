from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.exceptions import ForbiddenError, NotFoundError
from app.models.enums import DatasetLayer
from app.schemas.catalog import (
    DatasetCreate,
    DatasetFileOut,
    DatasetListOut,
    DatasetOut,
    DatasetStats,
)
from app.services.catalog_service import (
    create_dataset,
    delete_dataset,
    get_dataset,
    get_dataset_files,
    get_download_url,
    get_stats,
    list_datasets,
)

router = APIRouter(prefix="/catalog", tags=["catalog"])


@router.get("", response_model=DatasetListOut)
async def list_datasets_route(
    layer: Annotated[DatasetLayer | None, Query()] = None,
    source: Annotated[str | None, Query()] = None,
    q: Annotated[str | None, Query()] = None,
    tags: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    session: Annotated[AsyncSession, Depends(get_session)] = None,  # type: ignore[assignment]
) -> DatasetListOut:
    items, total = await list_datasets(session, layer, source, q, tags, limit, offset)
    return DatasetListOut(items=[DatasetOut.model_validate(d) for d in items], total=total)


@router.get("/stats", response_model=DatasetStats)
async def dataset_stats_route(
    session: Annotated[AsyncSession, Depends(get_session)] = None,  # type: ignore[assignment]
) -> DatasetStats:
    return await get_stats(session)


@router.get("/{dataset_id}", response_model=DatasetOut)
async def get_dataset_route(
    dataset_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)] = None,  # type: ignore[assignment]
) -> DatasetOut:
    dataset = await get_dataset(session, dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return DatasetOut.model_validate(dataset)


@router.get("/{dataset_id}/files", response_model=list[DatasetFileOut])
async def list_dataset_files_route(
    dataset_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)] = None,  # type: ignore[assignment]
) -> list[DatasetFileOut]:
    try:
        dataset, objects = await get_dataset_files(session, dataset_id)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return [DatasetFileOut.model_validate(obj) for obj in objects]


@router.get("/{dataset_id}/download/{filename:path}")
async def download_file_route(
    dataset_id: uuid.UUID,
    filename: str,
    session: Annotated[AsyncSession, Depends(get_session)] = None,  # type: ignore[assignment]
) -> dict[str, str]:
    try:
        url = await get_download_url(session, dataset_id, filename)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"url": url}


@router.post("", response_model=DatasetOut, status_code=201)
async def create_dataset_route(
    data: DatasetCreate,
    session: Annotated[AsyncSession, Depends(get_session)] = None,  # type: ignore[assignment]
) -> DatasetOut:
    dataset = await create_dataset(session, data)
    return DatasetOut.model_validate(dataset)


@router.delete("/{dataset_id}", status_code=204)
async def delete_dataset_route(
    dataset_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)] = None,  # type: ignore[assignment]
) -> None:
    try:
        await delete_dataset(session, dataset_id)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
