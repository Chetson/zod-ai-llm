from __future__ import annotations

import json

import httpx
import pytest

from app.config import Settings
from app.embeddings import EmbeddingClient, EmbeddingError


def make_settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "embedding_api_key": "test-key",
        "embedding_base_url": "https://example.test/v1",
        "embedding_model": "test-model",
        "embedding_dimensions": 3,
        "embedding_batch_size": 2,
        "embedding_max_retries": 3,
    }
    values.update(overrides)
    return Settings(**values)


@pytest.mark.asyncio
async def test_embeddings_are_batched_and_ordered() -> None:
    requests: list[dict[str, object]] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        requests.append(payload)
        data = [
            {"index": index, "embedding": [float(index), 0.0, 1.0]}
            for index, _ in enumerate(payload["input"])
        ]
        return httpx.Response(200, json={"data": data})

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as http_client:
        client = EmbeddingClient(make_settings(), client=http_client)
        vectors = await client.embed_documents(["a", "b", "c"])

    assert [len(request["input"]) for request in requests] == [2, 1]
    assert vectors == [[0.0, 0.0, 1.0], [1.0, 0.0, 1.0], [0.0, 0.0, 1.0]]


@pytest.mark.asyncio
async def test_query_prefix_is_applied() -> None:
    captured: list[str] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        captured.extend(payload["input"])
        return httpx.Response(
            200,
            json={"data": [{"index": 0, "embedding": [1.0, 0.0, 0.0]}]},
        )

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as http_client:
        client = EmbeddingClient(
            make_settings(embedding_query_prefix="query: "), client=http_client
        )
        await client.embed_query("привет")

    assert captured == ["query: привет"]


@pytest.mark.asyncio
async def test_retry_on_rate_limit() -> None:
    attempts = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return httpx.Response(429, headers={"Retry-After": "0"}, json={})
        return httpx.Response(
            200,
            json={"data": [{"index": 0, "embedding": [1.0, 0.0, 0.0]}]},
        )

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as http_client:
        client = EmbeddingClient(
            make_settings(embedding_max_retries=3), client=http_client
        )
        vector = await client.embed_query("a")

    assert attempts == 2
    assert vector == [1.0, 0.0, 0.0]


@pytest.mark.asyncio
async def test_dimension_mismatch_raises() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"data": [{"index": 0, "embedding": [1.0, 2.0]}]},
        )

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as http_client:
        client = EmbeddingClient(make_settings(), client=http_client)
        with pytest.raises(EmbeddingError, match="длиной 2"):
            await client.embed_query("a")


@pytest.mark.asyncio
async def test_missing_api_key_raises() -> None:
    client = EmbeddingClient(
        make_settings(embedding_api_key=None, opencode_api_key=None)
    )
    try:
        with pytest.raises(EmbeddingError, match="OPENCODE_API_KEY"):
            await client.embed_query("a")
    finally:
        await client.aclose()
