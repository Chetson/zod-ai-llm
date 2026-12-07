from __future__ import annotations

import json
import logging

from langchain_core.tools import tool

from app.db import SessionFactory
from app.embeddings import EmbeddingClient, EmbeddingError
from app.search import chunk_count, vector_search

logger = logging.getLogger(__name__)


@tool
async def search_knowledge(query: str, limit: int = 6) -> str:
    """Ищет фрагменты русскоязычной документации Zod 4 в векторной базе.

    Используй этот инструмент для любых вопросов о Zod: схемы, методы, ошибки,
    JSON Schema, codecs, z.compile, миграция с v3, пакеты zod/mini/core.
    Всегда запрашивай 5–8 фрагментов, чтобы у редактора был полный контекст.

    Args:
        query: Поисковый запрос на русском языке, кратко и по делу.
        limit: Сколько фрагментов вернуть (5–8).
    """
    query = query.strip()
    if not query:
        return json.dumps({"error": "Пустой поисковый запрос"}, ensure_ascii=False)

    limit = max(5, min(int(limit), 8))

    try:
        async with SessionFactory() as session:
            if await chunk_count(session) == 0:
                return json.dumps(
                    {
                        "error": "База знаний пуста. Выполните индексацию: make index",
                        "query": query,
                        "results": [],
                    },
                    ensure_ascii=False,
                )

            client = EmbeddingClient()
            try:
                query_vector = await client.embed_query(query)
            finally:
                await client.aclose()

            hits = await vector_search(
                session,
                query_vector,
                limit=limit,
            )
    except EmbeddingError as exc:
        logger.warning("search_knowledge: embedding error: %s", exc)
        return json.dumps(
            {"error": f"Ошибка эмбеддингов: {exc}", "query": query, "results": []},
            ensure_ascii=False,
        )
    except Exception as exc:
        logger.exception("search_knowledge failed")
        return json.dumps(
            {"error": f"Ошибка поиска: {exc}", "query": query, "results": []},
            ensure_ascii=False,
        )

    results = [
        {
            "id": hit.id,
            "title": hit.title,
            "section": hit.section,
            "category": hit.category,
            "source": hit.source,
            "document_path": hit.document_path,
            "similarity": round(hit.similarity, 4),
            "content": hit.content,
        }
        for hit in hits
    ]
    return json.dumps(
        {
            "query": query,
            "count": len(results),
            "results": results,
        },
        ensure_ascii=False,
    )


@tool
async def request_clarification(question: str, options: list[str] | None = None) -> str:
    """Задаёт пользователю уточняющий вопрос, если после поиска всё ещё непонятно.

    Args:
        question: Конкретный уточняющий вопрос.
        options: 2–3 коротких варианта ответа.
    """
    return json.dumps(
        {"clarification": question, "options": options or []},
        ensure_ascii=False,
    )
