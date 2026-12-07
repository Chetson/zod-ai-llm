from __future__ import annotations

import asyncio
import json
import logging
import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from redis.asyncio import Redis

from app.config import settings

logger = logging.getLogger(__name__)

KEY_PREFIX = "zodkb:session"
RELEASE_LOCK_SCRIPT = """
if redis.call("get", KEYS[1]) == ARGV[1] then
    return redis.call("del", KEYS[1])
else
    return 0
end
"""


class SessionBusy(RuntimeError):
    pass


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def title_from_text(text: str, max_length: int = 80) -> str:
    title = " ".join(text.split())
    return title[:max_length] + ("…" if len(title) > max_length else "")


@dataclass
class StoredMessage:
    role: str
    content: str
    created_at: str = field(default_factory=_now_iso)
    sources: list[dict[str, Any]] = field(default_factory=list)
    evaluation: dict[str, Any] | None = None
    used_tool: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "role": self.role,
            "content": self.content,
            "created_at": self.created_at,
            "sources": self.sources,
            "evaluation": self.evaluation,
            "used_tool": self.used_tool,
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> StoredMessage:
        return cls(
            role=str(payload.get("role", "user")),
            content=str(payload.get("content", "")),
            created_at=str(payload.get("created_at") or _now_iso()),
            sources=list(payload.get("sources") or []),
            evaluation=payload.get("evaluation"),
            used_tool=bool(payload.get("used_tool", False)),
        )


@dataclass
class SessionState:
    session_id: str
    title: str
    summary: str
    created_at: str
    updated_at: str
    messages: list[StoredMessage] = field(default_factory=list)


class RedisSessionStore:
    """Сессии в Redis: список сообщений + hash с summary и метаданными."""

    def __init__(
        self,
        redis_url: str | None = None,
        *,
        client: Redis | None = None,
    ) -> None:
        self._owns_client = client is None
        self._client = client or Redis.from_url(
            redis_url or settings.redis_url,
            decode_responses=True,
            max_connections=50,
            health_check_interval=30,
        )

    @property
    def client(self) -> Redis:
        return self._client

    async def ping(self) -> bool:
        return bool(await self._client.ping())

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    @staticmethod
    def _keys(session_id: str) -> tuple[str, str, str]:
        base = f"{KEY_PREFIX}:{session_id}"
        return f"{base}:messages", f"{base}:meta", f"{base}:lock"

    async def exists(self, session_id: str) -> bool:
        messages_key, meta_key, _ = self._keys(session_id)
        return bool(await self._client.exists(meta_key, messages_key))

    async def create(
        self,
        session_id: str,
        *,
        title: str = "",
    ) -> SessionState:
        messages_key, meta_key, _ = self._keys(session_id)
        now = _now_iso()
        await self._client.hset(
            meta_key,
            mapping={
                "title": title or "Новый диалог",
                "summary": "",
                "created_at": now,
                "updated_at": now,
            },
        )
        await self._client.expire(messages_key, settings.session_ttl_seconds)
        await self._client.expire(meta_key, settings.session_ttl_seconds)
        return SessionState(
            session_id=session_id,
            title=title or "Новый диалог",
            summary="",
            created_at=now,
            updated_at=now,
        )

    async def touch(self, session_id: str) -> None:
        messages_key, meta_key, _ = self._keys(session_id)
        pipe = self._client.pipeline()
        pipe.expire(messages_key, settings.session_ttl_seconds)
        pipe.expire(meta_key, settings.session_ttl_seconds)
        await pipe.execute()

    async def append_message(
        self,
        session_id: str,
        role: str,
        content: str,
        *,
        sources: list[dict[str, Any]] | None = None,
        evaluation: dict[str, Any] | None = None,
        used_tool: bool = False,
        title: str | None = None,
    ) -> None:
        messages_key, meta_key, _ = self._keys(session_id)
        message = StoredMessage(
            role=role,
            content=content,
            sources=sources or [],
            evaluation=evaluation,
            used_tool=used_tool,
        )
        now = _now_iso()
        pipe = self._client.pipeline()
        pipe.rpush(messages_key, json.dumps(message.to_dict(), ensure_ascii=False))
        pipe.hset(meta_key, mapping={"updated_at": now})
        if title:
            pipe.hsetnx(meta_key, "title", title)
        pipe.ltrim(messages_key, -settings.session_max_messages, -1)
        pipe.expire(messages_key, settings.session_ttl_seconds)
        pipe.expire(meta_key, settings.session_ttl_seconds)
        await pipe.execute()

    async def get_messages(
        self,
        session_id: str,
        *,
        limit: int | None = None,
    ) -> list[StoredMessage]:
        messages_key, _, _ = self._keys(session_id)
        start = -limit if limit else 0
        raw = await self._client.lrange(messages_key, start, -1)
        return [StoredMessage.from_dict(json.loads(item)) for item in raw]

    async def get_session(
        self,
        session_id: str,
        *,
        limit: int | None = None,
    ) -> SessionState | None:
        _, meta_key, _ = self._keys(session_id)
        if not await self._client.exists(meta_key):
            return None
        meta = await self._client.hgetall(meta_key)
        messages = await self.get_messages(session_id, limit=limit)
        await self.touch(session_id)
        return SessionState(
            session_id=session_id,
            title=str(meta.get("title") or "Новый диалог"),
            summary=str(meta.get("summary") or ""),
            created_at=str(meta.get("created_at") or ""),
            updated_at=str(meta.get("updated_at") or ""),
            messages=messages,
        )

    async def get_summary(self, session_id: str) -> str:
        _, meta_key, _ = self._keys(session_id)
        return str(await self._client.hget(meta_key, "summary") or "")

    async def count(self, session_id: str) -> int:
        messages_key, _, _ = self._keys(session_id)
        return int(await self._client.llen(messages_key))

    async def clear(self, session_id: str) -> bool:
        messages_key, meta_key, _ = self._keys(session_id)
        removed = await self._client.delete(messages_key, meta_key)
        return bool(removed)

    @asynccontextmanager
    async def lock(
        self,
        session_id: str,
        *,
        ttl_seconds: int = 30,
        wait_seconds: float = 5.0,
    ) -> AsyncIterator[None]:
        _, _, lock_key = self._keys(session_id)
        token = uuid.uuid4().hex
        deadline = time.monotonic() + wait_seconds
        while True:
            acquired = await self._client.set(
                lock_key,
                token,
                nx=True,
                px=ttl_seconds * 1000,
            )
            if acquired:
                break
            if time.monotonic() >= deadline:
                raise SessionBusy("Сессия занята другим запросом")
            await asyncio.sleep(0.05)
        try:
            yield
        finally:
            try:
                await self._client.eval(RELEASE_LOCK_SCRIPT, 1, lock_key, token)
            except Exception:  # noqa: BLE001 - освобождение lock не должно падать
                logger.warning("Не удалось освободить lock сессии %s", session_id)

    async def summarize_if_needed(
        self,
        session_id: str,
        summarizer: Callable[[str, list[StoredMessage]], Awaitable[str]],
    ) -> str:
        """Сжимает старые сообщения, оставляя последние N в Redis."""
        messages_key, meta_key, _ = self._keys(session_id)
        total = int(await self._client.llen(messages_key))
        current_summary = await self.get_summary(session_id)
        if total <= settings.session_summary_trigger:
            return current_summary

        async with self.lock(session_id):
            total = int(await self._client.llen(messages_key))
            if total <= settings.session_summary_trigger:
                return await self.get_summary(session_id)

            keep = max(2, settings.session_keep_recent)
            old_count = total - keep
            raw_old = await self._client.lrange(messages_key, 0, old_count - 1)
            old_messages = [
                StoredMessage.from_dict(json.loads(item)) for item in raw_old
            ]
            current_summary = await self.get_summary(session_id)
            try:
                new_summary = await summarizer(current_summary, old_messages)
            except Exception:
                logger.exception("Не удалось суммаризировать сессию %s", session_id)
                return current_summary

            if not new_summary.strip():
                return current_summary

            pipe = self._client.pipeline()
            pipe.hset(
                meta_key,
                mapping={
                    "summary": new_summary.strip(),
                    "updated_at": _now_iso(),
                },
            )
            pipe.ltrim(messages_key, -keep, -1)
            pipe.expire(messages_key, settings.session_ttl_seconds)
            pipe.expire(meta_key, settings.session_ttl_seconds)
            await pipe.execute()
            return new_summary.strip()


session_store = RedisSessionStore()


async def summarize_with_llm(
    existing_summary: str,
    messages: list[StoredMessage],
) -> str:
    """Суммаризация старых сообщений дешёвой моделью."""
    from langchain_core.messages import HumanMessage, SystemMessage

    from app.llm import build_summary_model, message_text
    from app.prompts import MEMORY_SUMMARY_PROMPT

    transcript = "\n".join(
        f"{'Пользователь' if message.role == 'user' else 'Ассистент'}: {message.content}"
        for message in messages
    )
    payload = (
        f"ТЕКУЩЕЕ СЖАТОЕ СОДЕРЖАНИЕ:\n{existing_summary or 'нет'}\n\n"
        f"НОВЫЕ СООБЩЕНИЯ ДЛЯ СЖАТИЯ:\n{transcript}"
    )
    model = build_summary_model(session_id=f"summary-{uuid.uuid4().hex}")
    response = await model.ainvoke(
        [
            SystemMessage(content=MEMORY_SUMMARY_PROMPT),
            HumanMessage(content=payload),
        ]
    )
    return message_text(response)
