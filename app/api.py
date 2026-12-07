from __future__ import annotations

import json
from dataclasses import asdict
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.chat import (
    SESSION_ID_RE,
    ChatError,
    chat_config,
    complete_chat,
    resolve_session_id,
    stream_chat_events,
)
from app.config import settings
from app.db import get_session
from app.embeddings import EmbeddingClient, EmbeddingError
from app.memory import session_store
from app.models import Chunk
from app.schemas import (
    ChatConfigResponse,
    ChatRequest,
    ChatResponse,
    ChatSessionResponse,
    ChatSource,
    ChunkDetail,
    DocumentSummaryModel,
    EvalResult,
    SearchRequest,
    SearchResponse,
    SearchResult,
    SessionMessage,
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


def _sse(event: dict[str, object]) -> str:
    return (
        f"event: {event['event']}\n"
        f"data: {json.dumps(event['data'], ensure_ascii=False)}\n\n"
    )


@router.post("/chat/stream")
async def chat_stream(
    payload: ChatRequest,
    request: Request,
) -> StreamingResponse:
    session_id = resolve_session_id(payload.session_id)
    payload = payload.model_copy(update={"session_id": session_id})

    async def generate():
        async for event in stream_chat_events(payload):
            if await request.is_disconnected():
                break
            yield _sse(event)

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
            "X-Session-ID": session_id,
        },
    )


@router.post("/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest) -> ChatResponse:
    payload = payload.model_copy(
        update={"session_id": resolve_session_id(payload.session_id)}
    )
    try:
        return await complete_chat(payload)
    except ChatError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/chat/config", response_model=ChatConfigResponse)
async def get_chat_config() -> ChatConfigResponse:
    return await chat_config()


@router.get("/chat/session/{session_id}", response_model=ChatSessionResponse)
async def get_chat_session(
    session_id: str,
    limit: int = Query(default=200, ge=1, le=500),
) -> ChatSessionResponse:
    if not SESSION_ID_RE.fullmatch(session_id):
        raise HTTPException(status_code=400, detail="Некорректный session_id")
    state = await session_store.get_session(session_id, limit=limit)
    if state is None:
        raise HTTPException(status_code=404, detail="Сессия не найдена")
    return ChatSessionResponse(
        session_id=state.session_id,
        title=state.title,
        summary=state.summary,
        created_at=state.created_at,
        updated_at=state.updated_at,
        messages=[
            SessionMessage(
                role=message.role,
                content=message.content,
                created_at=message.created_at,
                sources=[ChatSource(**source) for source in message.sources],
                evaluation=(
                    EvalResult(**message.evaluation)
                    if message.evaluation
                    else None
                ),
                used_tool=message.used_tool,
            )
            for message in state.messages
        ],
    )


@router.delete("/chat/session/{session_id}")
async def delete_chat_session(session_id: str) -> dict[str, bool]:
    if not SESSION_ID_RE.fullmatch(session_id):
        raise HTTPException(status_code=400, detail="Некорректный session_id")
    return {"deleted": await session_store.clear(session_id)}
