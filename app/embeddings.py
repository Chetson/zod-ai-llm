from __future__ import annotations

import asyncio
import logging

import httpx

from app.config import Settings, settings

logger = logging.getLogger(__name__)

RETRYABLE_STATUS = {408, 409, 425, 429, 500, 502, 503, 504}


class EmbeddingError(RuntimeError):
    pass


class EmbeddingClient:
    """Клиент OpenAI-совместимого embeddings API OpenCode Go."""

    def __init__(
        self,
        config: Settings = settings,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self.settings = config
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(
            timeout=httpx.Timeout(config.embedding_timeout_seconds)
        )

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return await self.embed(texts, kind="document")

    async def embed_query(self, text: str) -> list[float]:
        vectors = await self.embed([text], kind="query")
        return vectors[0]

    async def embed(self, texts: list[str], *, kind: str = "document") -> list[list[float]]:
        if kind not in {"document", "query"}:
            raise ValueError("kind должен быть 'document' или 'query'")
        if not texts:
            return []

        api_key = self.settings.resolved_embedding_api_key
        if not api_key:
            raise EmbeddingError(
                "Не задан OPENCODE_API_KEY (или EMBEDDING_API_KEY). "
                "Создайте ключ в OpenCode Console и добавьте его в .env."
            )

        if kind == "query" and self.settings.embedding_query_prefix:
            texts = [self.settings.embedding_query_prefix + text for text in texts]

        batch_size = max(1, self.settings.embedding_batch_size)
        vectors: list[list[float]] = []
        for start in range(0, len(texts), batch_size):
            batch = texts[start : start + batch_size]
            vectors.extend(await self._embed_batch(batch))
        return vectors

    async def _embed_batch(self, texts: list[str]) -> list[list[float]]:
        payload: dict[str, object] = {
            "model": self.settings.embedding_model,
            "input": texts,
        }
        if self.settings.embedding_send_dimensions:
            payload["dimensions"] = self.settings.embedding_dimensions

        data = await self._post(payload)
        items = data.get("data")
        if not isinstance(items, list) or len(items) != len(texts):
            raise EmbeddingError(
                "Некорректный ответ embeddings API: ожидался "
                f"{len(texts)} вектор(ов), получено "
                f"{len(items) if isinstance(items, list) else 'неизвестно'}."
            )

        vectors: list[list[float] | None] = [None] * len(texts)
        for position, item in enumerate(items):
            index = int(item.get("index", position))
            embedding = item.get("embedding")
            if not isinstance(embedding, list):
                raise EmbeddingError("В ответе embeddings API отсутствует embedding.")
            if index < 0 or index >= len(texts):
                raise EmbeddingError(f"Некорректный index={index} в ответе embeddings API.")
            vector = [float(value) for value in embedding]
            expected = self.settings.embedding_dimensions
            if expected and len(vector) != expected:
                raise EmbeddingError(
                    f"Модель {self.settings.embedding_model} вернула вектор длиной "
                    f"{len(vector)}, ожидалось {expected}. Проверьте "
                    "EMBEDDING_DIMENSIONS (по умолчанию 1024, диапазон MRL: 32–4096)."
                )
            vectors[index] = vector

        if any(vector is None for vector in vectors):
            raise EmbeddingError("В ответе embeddings API не хватает векторов.")
        return [vector for vector in vectors if vector is not None]

    async def _post(self, payload: dict[str, object]) -> dict[str, object]:
        url = f"{self.settings.embedding_base_url.rstrip('/')}/embeddings"
        headers = {
            "Authorization": f"Bearer {self.settings.resolved_embedding_api_key}",
            "Content-Type": "application/json",
        }
        retries = max(1, self.settings.embedding_max_retries)
        last_error: Exception | None = None

        for attempt in range(1, retries + 1):
            try:
                response = await self._client.post(url, json=payload, headers=headers)
            except httpx.HTTPError as exc:
                last_error = exc
                if attempt == retries:
                    break
                await asyncio.sleep(min(2 ** (attempt - 1), 20))
                continue

            if response.status_code == 200:
                try:
                    body = response.json()
                except ValueError as exc:
                    raise EmbeddingError("Embeddings API вернул не JSON.") from exc
                if not isinstance(body, dict):
                    raise EmbeddingError("Embeddings API вернул неожиданный JSON.")
                usage = body.get("usage")
                if isinstance(usage, dict):
                    logger.info(
                        "embeddings: model=%s tokens=%s",
                        self.settings.embedding_model,
                        usage.get("total_tokens") or usage.get("prompt_tokens"),
                    )
                return body

            detail = response.text[:500]
            if response.status_code in RETRYABLE_STATUS and attempt < retries:
                retry_after = response.headers.get("Retry-After")
                delay = min(2 ** (attempt - 1), 20)
                if retry_after and retry_after.isdigit():
                    delay = max(delay, int(retry_after))
                logger.warning(
                    "embeddings: HTTP %s, повтор через %s с (попытка %s/%s)",
                    response.status_code,
                    delay,
                    attempt,
                    retries,
                )
                await asyncio.sleep(delay)
                continue

            hint = ""
            if response.status_code in {401, 403}:
                hint = " Проверьте OPENCODE_API_KEY и доступ к embedding-модели в Go."
            raise EmbeddingError(
                f"Embeddings API вернул HTTP {response.status_code}: {detail}{hint}"
            )

        raise EmbeddingError(f"Не удалось получить эмбеддинги: {last_error}")
