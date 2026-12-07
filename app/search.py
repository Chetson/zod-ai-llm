from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import Chunk

CATEGORY_BOOST = {
    "getting-started": 0.08,
    "api": 0.07,
    "errors": 0.05,
    "packages": 0.04,
    "integrations": 0.03,
    "v4": 0.02,
    "web": 0.5,
    "blog": 0.0,
}


@dataclass(frozen=True)
class SearchHit:
    id: str
    document_path: str
    title: str
    section: str
    category: str
    source: str
    ordinal: int
    content: str
    distance: float
    similarity: float


def _validate_vector(vector: list[float]) -> None:
    if len(vector) != settings.embedding_dimensions:
        raise ValueError(
            f"Длина вектора запроса {len(vector)} не совпадает с "
            f"EMBEDDING_DIMENSIONS={settings.embedding_dimensions}."
        )


async def vector_search(
    session: AsyncSession,
    query_vector: list[float],
    *,
    limit: int = 10,
    category: str | None = None,
    source: str | None = None,
    min_similarity: float | None = None,
) -> list[SearchHit]:
    _validate_vector(query_vector)
    distance = Chunk.embedding.cosine_distance(query_vector)

    stmt = select(Chunk, distance.label("distance"))
    if category:
        stmt = stmt.where(Chunk.category == category)
    if source:
        stmt = stmt.where(Chunk.source == source)
    if min_similarity is not None:
        stmt = stmt.where(distance <= 1 - min_similarity)
    candidate_limit = max(limit * 4, limit + 10)
    stmt = stmt.order_by(distance).limit(candidate_limit)

    rows = (await session.execute(stmt)).all()
    rows = sorted(
        rows,
        key=lambda row: float(row[1]) - CATEGORY_BOOST.get(row[0].category, 0.0),
    )[:limit]
    return [
        SearchHit(
            id=chunk.id,
            document_path=chunk.document_path,
            title=chunk.title,
            section=chunk.section,
            category=chunk.category,
            source=chunk.source,
            ordinal=chunk.ordinal,
            content=chunk.content,
            distance=float(row_distance),
            similarity=1.0 - float(row_distance),
        )
        for chunk, row_distance in rows
    ]


async def chunk_count(session: AsyncSession) -> int:
    return int(await session.scalar(select(func.count()).select_from(Chunk)) or 0)


async def stats(session: AsyncSession) -> dict[str, object]:
    total_chunks = await chunk_count(session)
    total_documents = int(
        await session.scalar(select(func.count(Chunk.document_path.distinct()))) or 0
    )
    category_rows = (
        await session.execute(
            select(Chunk.category, func.count())
            .group_by(Chunk.category)
            .order_by(Chunk.category)
        )
    ).all()
    models = list(
        (
            await session.execute(
                select(Chunk.embedding_model)
                .distinct()
                .order_by(Chunk.embedding_model)
            )
        )
        .scalars()
        .all()
    )
    last_updated = await session.scalar(select(func.max(Chunk.updated_at)))
    return {
        "total_chunks": total_chunks,
        "total_documents": total_documents,
        "by_category": {category: count for category, count in category_rows},
        "embedding_models": models,
        "embedding_dimensions": settings.embedding_dimensions,
        "last_updated": last_updated,
    }


@dataclass(frozen=True)
class DocumentSummary:
    document_path: str
    title: str
    category: str
    source: str
    chunks: int
    updated_at: datetime | None


async def list_documents(session: AsyncSession) -> list[DocumentSummary]:
    rows = (
        await session.execute(
            select(
                Chunk.document_path,
                func.min(Chunk.title),
                func.min(Chunk.category),
                func.min(Chunk.source),
                func.count(),
                func.max(Chunk.updated_at),
            )
            .group_by(Chunk.document_path)
            .order_by(Chunk.document_path)
        )
    ).all()
    return [
        DocumentSummary(
            document_path=path,
            title=title or "",
            category=category or "",
            source=source or "",
            chunks=int(count),
            updated_at=updated_at,
        )
        for path, title, category, source, count, updated_at in rows
    ]
