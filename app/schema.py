from __future__ import annotations

import logging

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import engine
from app.models import Base

logger = logging.getLogger(__name__)

SCHEMA_VERSION = "1"
HNSW_MAX_HALFVEC_DIMENSIONS = 4000


async def ensure_schema(recreate: bool = False) -> None:
    """Создаёт extension, таблицы, HNSW-индекс и служебные метаданные."""
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))

        if recreate:
            logger.warning("Пересоздаю таблицы chunks и app_meta")
            await conn.execute(text("DROP TABLE IF EXISTS chunks CASCADE"))
            await conn.execute(text("DROP TABLE IF EXISTS app_meta"))

        await conn.run_sync(Base.metadata.create_all)
        await conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS app_meta (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
                """
            )
        )

        stored_dimensions = (
            await conn.execute(
                text("SELECT value FROM app_meta WHERE key = 'embedding_dimensions'")
            )
        ).scalar_one_or_none()
        if stored_dimensions is not None and int(stored_dimensions) != settings.embedding_dimensions:
            raise RuntimeError(
                "Размерность эмбеддингов в БД "
                f"({stored_dimensions}) не совпадает с EMBEDDING_DIMENSIONS "
                f"({settings.embedding_dimensions}). Пересоздайте схему: "
                "zod-kb init-db --recreate (удалит все векторы)."
            )

        await conn.execute(
            text(
                """
                INSERT INTO app_meta (key, value)
                VALUES ('embedding_dimensions', :value)
                ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value
                """
            ),
            {"value": str(settings.embedding_dimensions)},
        )
        await conn.execute(
            text(
                """
                INSERT INTO app_meta (key, value)
                VALUES ('schema_version', :value)
                ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value
                """
            ),
            {"value": SCHEMA_VERSION},
        )

        if settings.embedding_dimensions <= HNSW_MAX_HALFVEC_DIMENSIONS:
            await conn.execute(
                text(
                    """
                    CREATE INDEX IF NOT EXISTS ix_chunks_embedding_hnsw
                    ON chunks USING hnsw (embedding halfvec_cosine_ops)
                    """
                )
            )
        else:
            logger.warning(
                "EMBEDDING_DIMENSIONS=%s больше %s: HNSW-индекс не создан, "
                "поиск будет последовательным.",
                settings.embedding_dimensions,
                HNSW_MAX_HALFVEC_DIMENSIONS,
            )


async def get_meta(session: AsyncSession, key: str) -> str | None:
    result = await session.execute(
        text("SELECT value FROM app_meta WHERE key = :key"), {"key": key}
    )
    return result.scalar_one_or_none()


async def set_meta(session: AsyncSession, key: str, value: str) -> None:
    await session.execute(
        text(
            """
            INSERT INTO app_meta (key, value)
            VALUES (:key, :value)
            ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value
            """
        ),
        {"key": key, "value": value},
    )
