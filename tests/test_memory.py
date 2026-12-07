from __future__ import annotations

import pytest
from fakeredis.aioredis import FakeRedis

from app.config import settings
from app.memory import RedisSessionStore, StoredMessage, title_from_text


@pytest.fixture
async def store() -> RedisSessionStore:
    client = FakeRedis(decode_responses=True)
    session_store = RedisSessionStore(client=client)
    yield session_store
    await client.aclose()


@pytest.mark.asyncio
async def test_session_append_and_restore(store: RedisSessionStore) -> None:
    session_id = "test-session-123"
    assert await store.get_session(session_id) is None

    await store.create(session_id, title="Тест")
    await store.append_message(session_id, "user", "Привет")
    await store.append_message(session_id, "assistant", "Здравствуйте")

    state = await store.get_session(session_id)
    assert state is not None
    assert state.title == "Тест"
    assert [message.content for message in state.messages] == [
        "Привет",
        "Здравствуйте",
    ]
    assert await store.count(session_id) == 2

    assert await store.clear(session_id) is True
    assert await store.get_session(session_id) is None


@pytest.mark.asyncio
async def test_session_summary_trims_old_messages(
    store: RedisSessionStore,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "session_summary_trigger", 4)
    monkeypatch.setattr(settings, "session_keep_recent", 2)

    session_id = "test-summary-123"
    await store.create(session_id, title="Summary")
    for index in range(6):
        await store.append_message(session_id, "user", f"msg-{index}")

    async def summarizer(existing: str, messages: list[StoredMessage]) -> str:
        assert existing == ""
        assert len(messages) == 4
        return "сжатая история"

    summary = await store.summarize_if_needed(session_id, summarizer)
    assert summary == "сжатая история"
    assert await store.count(session_id) == 2
    assert await store.get_summary(session_id) == "сжатая история"


@pytest.mark.asyncio
async def test_session_lock_prevents_parallel_summary(store: RedisSessionStore) -> None:
    session_id = "test-lock-123"
    await store.create(session_id, title="Lock")

    async with store.lock(session_id):
        with pytest.raises(Exception, match="занята"):
            async with store.lock(session_id, wait_seconds=0.1):
                pass


def test_title_from_text() -> None:
    assert title_from_text("  Как\nрасширить объект?  ") == "Как расширить объект?"
    assert len(title_from_text("x" * 200)) <= 81
