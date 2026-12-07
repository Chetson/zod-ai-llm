from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import router
from app.config import settings
from app.db import SessionFactory, engine
from app.memory import session_store
from app.schema import ensure_schema, get_meta
from app.schemas import HealthResponse
from app.search import chunk_count

logger = logging.getLogger(__name__)

STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    logger.info("Инициализация схемы pgvector")
    await ensure_schema()
    try:
        await session_store.ping()
    except Exception:
        logger.exception("Redis недоступен на старте")
    yield
    await session_store.aclose()
    await engine.dispose()


app = FastAPI(
    title="Zod Knowledge Base API",
    description=(
        "Поиск по русскоязычной документации Zod 4 с использованием "
        "pgvector и эмбеддингов OpenCode Go."
    ),
    version="0.1.0",
    lifespan=lifespan,
)

origins = settings.cors_origin_list
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=origins != ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Session-ID"],
)

app.include_router(router)
if STATIC_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
async def root() -> dict[str, str]:
    return {
        "service": "zod-kb",
        "chat": "/chat",
        "docs": "/docs",
        "health": "/health",
        "search": "POST /api/search",
    }


@app.get("/chat", include_in_schema=False)
async def chat_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "chat.html")


@app.get("/health", response_model=HealthResponse, tags=["system"])
async def health() -> HealthResponse:
    try:
        async with SessionFactory() as session:
            chunks = await chunk_count(session)
            indexed_model = await get_meta(session, "embedding_model")
    except Exception as exc:
        raise HTTPException(status_code=503, detail="База недоступна") from exc

    try:
        redis_ok = await session_store.ping()
    except Exception:  # noqa: BLE001
        redis_ok = False

    status = "ok" if chunks else "empty"
    if not redis_ok:
        status = "degraded"

    return HealthResponse(
        status=status,
        chunks=chunks,
        embedding_model=settings.embedding_model,
        indexed_model=indexed_model,
        model_matches=indexed_model in (None, settings.embedding_model),
        redis="ok" if redis_ok else "error",
    )
