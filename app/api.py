from __future__ import annotations

from dataclasses import asdict
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import get_session
from app.embeddings import EmbeddingClient, EmbeddingError
from app.models import Chunk
from app.schemas import (
    ChunkDetail,
    DocumentSummaryModel,
    SearchRequest,
    SearchResponse,
    SearchResult,
    StatsResponse,
)
from app.search import (
    chunk_count,
    list_documents,
    stats,
    vector_search,
)

SessionDep = Annotated[AsyncSession, Depends(get_session)]


async def require_api_key(
    x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
) -> None:
    if settings.api_auth_token and x_api_key != settings.api_auth_token:
        raise HTTPException(status_code=401, detail="Неверный или отсутствующий X-API-Key")


router = APIRouter(
    prefix="/api",
    tags=["knowledge-base"],
    dependencies=[Depends(require_api_key)],
)


@router.post("/search", response_model=SearchResponse)
async def search(
    request: SearchRequest,
    session: SessionDep,
) -> SearchResponse:
    total = await chunk_count(session)
    if total == 0:
        return SearchResponse(
            query=request.query,
            model=settings.embedding_model,
            count=0,
            results=[],
        )

    client = EmbeddingClient()
    try:
        query_vector = await client.embed_query(request.query)
    except EmbeddingError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    finally:
        await client.aclose()

    hits = await vector_search(
        session,
        query_vector,
        limit=request.limit,
        category=request.category,
        source=request.source,
        min_similarity=request.min_similarity,
    )
    return SearchResponse(
        query=request.query,
        model=settings.embedding_model,
        count=len(hits),
        results=[SearchResult(**asdict(hit)) for hit in hits],
    )


@router.get("/stats", response_model=StatsResponse)
async def get_stats(session: SessionDep) -> StatsResponse:
    return StatsResponse(**await stats(session))


@router.get("/documents", response_model=list[DocumentSummaryModel])
async def get_documents(session: SessionDep) -> list[DocumentSummaryModel]:
    documents = await list_documents(session)
    return [DocumentSummaryModel(**asdict(document)) for document in documents]


@router.get("/chunks/{chunk_id}", response_model=ChunkDetail)
async def get_chunk(
    chunk_id: str,
    session: SessionDep,
) -> ChunkDetail:
    chunk = await session.get(Chunk, chunk_id)
    if chunk is None:
        raise HTTPException(status_code=404, detail="Чанк не найден")
    return ChunkDetail.model_validate(chunk)


@router.get("/categories", response_model=list[str])
async def get_categories(
    session: SessionDep,
    limit: int = Query(default=100, ge=1, le=1000),
) -> list[str]:
    rows = (
        await session.execute(
            select(Chunk.category)
            .distinct()
            .order_by(Chunk.category)
            .limit(limit)
        )
    ).all()
    return [row[0] for row in rows]
