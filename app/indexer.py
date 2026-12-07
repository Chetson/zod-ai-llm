from __future__ import annotations

import hashlib
import json
import logging
import time
from collections.abc import Iterator
from dataclasses import asdict, dataclass
from pathlib import Path

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.chunking import chunks_stale, write_chunks
from app.config import Settings, settings
from app.db import SessionFactory
from app.embeddings import EmbeddingClient, EmbeddingError
from app.models import Chunk
from app.schema import ensure_schema, set_meta

logger = logging.getLogger(__name__)


@dataclass
class IndexReport:
    total_chunks: int
    total_documents: int
    added: int
    updated: int
    skipped: int
    to_embed: int
    embedded: int
    pruned: int
    regenerated: bool
    dry_run: bool
    model: str
    dimensions: int
    seconds: float

    def as_dict(self) -> dict[str, object]:
        return asdict(self)


def _batched(items: list[str], size: int) -> Iterator[list[str]]:
    for start in range(0, len(items), size):
        yield items[start : start + size]


def load_chunks(path: Path, *, limit: int | None = None) -> list[dict[str, object]]:
    if not path.exists():
        raise RuntimeError(f"Файл чанков не найден: {path}")
    chunks: list[dict[str, object]] = []
    seen: set[str] = set()
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            chunk = json.loads(line)
            chunk_id = str(chunk["id"])
            if chunk_id in seen:
                raise RuntimeError(f"Дублирующийся id чанка в {path}: {chunk_id}")
            seen.add(chunk_id)
            if not chunk.get("content_hash"):
                chunk["content_hash"] = hashlib.sha256(
                    str(chunk["text"]).encode("utf-8")
                ).hexdigest()
            chunks.append(chunk)
            if limit is not None and len(chunks) >= limit:
                break
    return chunks


async def _upsert(session: AsyncSession, rows: list[dict[str, object]]) -> None:
    if not rows:
        return
    stmt = pg_insert(Chunk).values(rows)
    update_columns = (
        "document_path",
        "title",
        "section",
        "category",
        "source",
        "ordinal",
        "content",
        "content_hash",
        "embedding_model",
        "embedding",
    )
    update_values = {
        column: getattr(stmt.excluded, column) for column in update_columns
    }
    update_values["updated_at"] = func.now()
    stmt = stmt.on_conflict_do_update(
        index_elements=[Chunk.id], set_=update_values
    )
    await session.execute(stmt)


async def _delete_ids(session: AsyncSession, ids: list[str]) -> None:
    for batch in _batched(ids, 500):
        await session.execute(delete(Chunk).where(Chunk.id.in_(batch)))


def _row(chunk: dict[str, object], model: str, vector: list[float]) -> dict[str, object]:
    return {
        "id": chunk["id"],
        "document_path": chunk["path"],
        "title": chunk["title"],
        "section": chunk["section"],
        "category": chunk["category"],
        "source": chunk["source"],
        "ordinal": chunk["ordinal"],
        "content": chunk["text"],
        "content_hash": chunk["content_hash"],
        "embedding_model": model,
        "embedding": vector,
    }


async def run_index(
    config: Settings = settings,
    *,
    refresh: bool | None = None,
    rebuild: bool = False,
    prune: bool = True,
    dry_run: bool = False,
    limit: int | None = None,
    batch_size: int | None = None,
) -> IndexReport:
    started = time.monotonic()
    if refresh is None:
        refresh = config.auto_refresh_chunks

    chunks_path = config.chunks_path
    regenerated = False
    if (
        refresh
        or not chunks_path.exists()
        or chunks_stale(config.knowledge_dir, chunks_path)
    ):
        count = write_chunks(
            chunks_path,
            knowledge_dir=config.knowledge_dir,
            max_chars=config.chunk_max_chars,
            overlap=config.chunk_overlap,
        )
        regenerated = True
        logger.info("Чанки пересобраны: %s", count)

    chunks = load_chunks(chunks_path, limit=limit)
    if not chunks:
        raise RuntimeError(f"В {chunks_path} нет чанков")

    await ensure_schema()
    total_documents = len({str(chunk["path"]) for chunk in chunks})
    prune = prune and limit is None

    async with SessionFactory() as session:
        existing = {
            row_id: (content_hash, model)
            for row_id, content_hash, model in (
                await session.execute(
                    select(Chunk.id, Chunk.content_hash, Chunk.embedding_model)
                )
            ).all()
        }

        if rebuild:
            if not dry_run:
                await session.execute(delete(Chunk))
                await session.commit()
            existing = {}

        added = 0
        updated = 0
        to_embed: list[dict[str, object]] = []
        for chunk in chunks:
            previous = existing.get(str(chunk["id"]))
            if previous is None:
                added += 1
                to_embed.append(chunk)
            elif (
                previous[0] != chunk["content_hash"]
                or previous[1] != config.embedding_model
            ):
                updated += 1
                to_embed.append(chunk)

        current_ids = {str(chunk["id"]) for chunk in chunks}
        stale_ids = (
            sorted(set(existing) - current_ids) if prune else []
        )

        report = IndexReport(
            total_chunks=len(chunks),
            total_documents=total_documents,
            added=added,
            updated=updated,
            skipped=len(chunks) - len(to_embed),
            to_embed=len(to_embed),
            embedded=0,
            pruned=len(stale_ids),
            regenerated=regenerated,
            dry_run=dry_run,
            model=config.embedding_model,
            dimensions=config.embedding_dimensions,
            seconds=0.0,
        )

        if dry_run:
            report.seconds = round(time.monotonic() - started, 2)
            return report

        if to_embed and not config.resolved_embedding_api_key:
            raise EmbeddingError(
                "Не задан OPENCODE_API_KEY (или EMBEDDING_API_KEY). "
                "Добавьте ключ OpenCode Go в .env и повторите индексацию."
            )

        effective_batch_size = max(1, batch_size or config.embedding_batch_size)
        client = EmbeddingClient(config)
        by_id = {str(chunk["id"]): chunk for chunk in to_embed}
        try:
            for batch in _batched(list(by_id), effective_batch_size):
                items = [by_id[chunk_id] for chunk_id in batch]
                vectors = await client.embed_documents(
                    [str(chunk["text"]) for chunk in items]
                )
                rows = [
                    _row(chunk, config.embedding_model, vector)
                    for chunk, vector in zip(items, vectors, strict=True)
                ]
                await _upsert(session, rows)
                await session.commit()
                report.embedded += len(rows)
                logger.info(
                    "Проиндексировано %s / %s",
                    report.embedded,
                    report.to_embed,
                )
        finally:
            await client.aclose()

        if stale_ids:
            await _delete_ids(session, stale_ids)
            await session.commit()
            logger.info("Удалено устаревших чанков: %s", len(stale_ids))

        await set_meta(session, "embedding_model", config.embedding_model)
        await session.commit()

    report.seconds = round(time.monotonic() - started, 2)
    return report


async def prune_only(config: Settings = settings) -> int:
    """Удаляет из БД чанки, которых больше нет в chunks.jsonl."""
    chunks = load_chunks(config.chunks_path)
    current_ids = {str(chunk["id"]) for chunk in chunks}
    async with SessionFactory() as session:
        existing_ids = set(
            (await session.execute(select(Chunk.id))).scalars().all()
        )
        stale = sorted(existing_ids - current_ids)
        if stale:
            await _delete_ids(session, stale)
            await session.commit()
        return len(stale)
