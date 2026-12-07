from __future__ import annotations

import asyncio
import json
import logging
import time
import uuid
from collections.abc import AsyncIterator
from typing import Any

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)

from app.config import settings
from app.db import SessionFactory
from app.eval import evaluate_answer
from app.llm import (
    LLMNotConfigured,
    build_formatter_model,
    build_lead_model,
    message_reasoning,
    message_text,
    message_usage,
)
from app.prompts import (
    FORMATTER_SYSTEM_PROMPT,
    LEAD_SYSTEM_PROMPT,
    build_formatter_payload,
    today_iso,
)
from app.schemas import (
    ChatConfigResponse,
    ChatMessage,
    ChatRequest,
    ChatResponse,
    ChatSource,
    ChatUsage,
    EvalResult,
)
from app.search import chunk_count
from app.tools import search_knowledge

logger = logging.getLogger(__name__)


class ChatError(RuntimeError):
    pass


def _status(message: str, phase: str) -> dict[str, Any]:
    return {"event": "status", "data": {"message": message, "phase": phase}}


def _add_usage(total: dict[str, int], usage: dict[str, int] | None) -> None:
    if not usage:
        return
    for key in ("input_tokens", "output_tokens", "total_tokens"):
        total[key] = total.get(key, 0) + int(usage.get(key, 0))


def _source_meta(source: dict[str, object]) -> dict[str, object]:
    return {
        "id": str(source.get("id", "")),
        "title": str(source.get("title", "")),
        "section": str(source.get("section", "")),
        "category": str(source.get("category", "")),
        "source": str(source.get("source", "")),
        "document_path": str(source.get("document_path", "")),
        "similarity": source.get("similarity"),
    }


def _history(messages: list[ChatMessage]) -> list[Any]:
    trimmed = messages[-max(1, settings.llm_history_messages) :]
    result: list[Any] = []
    for message in trimmed:
        if message.role == "user":
            result.append(HumanMessage(content=message.content))
        else:
            result.append(AIMessage(content=message.content))
    return result


async def stream_chat_events(request: ChatRequest) -> AsyncIterator[dict[str, Any]]:
    started = time.monotonic()
    messages = request.messages
    if not messages or messages[-1].role != "user":
        yield {
            "event": "error",
            "data": {"message": "Последнее сообщение должно быть от пользователя."},
        }
        return

    question = messages[-1].content
    history_for_formatter = [m.model_dump() for m in messages[:-1]][-6:]
    session_id = request.session_id or str(uuid.uuid4())

    if not settings.resolved_llm_api_key:
        yield {
            "event": "error",
            "data": {
                "message": (
                    "LLM не настроен: добавьте OPENCODE_API_KEY в .env и пересоздайте API "
                    "(docker compose up -d --force-recreate api)."
                )
            },
        }
        return

    try:
        async with SessionFactory() as session:
            total_chunks = await chunk_count(session)
    except Exception as exc:
        logger.exception("chat: database unavailable")
        yield {"event": "error", "data": {"message": f"База знаний недоступна: {exc}"}}
        return

    if total_chunks == 0:
        yield {
            "event": "error",
            "data": {
                "message": (
                    "База знаний пуста. Сначала выполните индексацию: make index "
                    "(нужен OPENCODE_API_KEY)."
                )
            },
        }
        return

    yield _status("Проверяю базу знаний…", "start")

    usage_total: dict[str, int] = {}
    sources_by_id: dict[str, dict[str, object]] = {}
    collected_text: list[str] = []
    research_text = ""
    used_tool = False

    try:
        lead_model = build_lead_model(session_id=session_id)
        lead_with_tools = lead_model.bind_tools([search_knowledge])
        conversation: list[Any] = [
            SystemMessage(content=LEAD_SYSTEM_PROMPT.format(today=today_iso())),
            *_history(messages),
        ]

        max_steps = max(1, settings.llm_agent_max_steps)
        for step in range(max_steps):
            yield _status(
                f"Ведущая модель анализирует вопрос (шаг {step + 1}/{max_steps})",
                "lead",
            )
            aggregated = None
            step_parts: list[str] = []

            async for chunk in lead_with_tools.astream(conversation):
                aggregated = chunk if aggregated is None else aggregated + chunk

                reasoning = message_reasoning(chunk)
                if reasoning:
                    yield {
                        "event": "thought",
                        "data": {"phase": "lead", "delta": reasoning},
                    }

                text = message_text(chunk)
                if text:
                    step_parts.append(text)
                    yield {
                        "event": "draft",
                        "data": {"phase": "lead", "delta": text},
                    }

            if aggregated is None:
                raise ChatError("Ведущая модель не вернула ответ.")

            step_text = "".join(step_parts).strip()
            if step_text:
                collected_text.append(step_text)
            _add_usage(usage_total, message_usage(aggregated))

            tool_calls = list(getattr(aggregated, "tool_calls", None) or [])
            if not tool_calls:
                research_text = step_text or message_text(aggregated).strip()
                break

            used_tool = True
            conversation.append(AIMessage(content=step_text, tool_calls=tool_calls))

            for call in tool_calls:
                name = str(call.get("name") or "unknown")
                call_id = str(call.get("id") or f"call_{step}_{name}")
                args = call.get("args") or {}
                if isinstance(args, str):
                    try:
                        args = json.loads(args)
                    except json.JSONDecodeError:
                        args = {}

                yield {
                    "event": "tool_call",
                    "data": {"id": call_id, "name": name, "args": args},
                }

                if name != "search_knowledge":
                    raw_result = json.dumps(
                        {"error": f"Неизвестный инструмент: {name}"},
                        ensure_ascii=False,
                    )
                else:
                    yield _status("Ищу фрагменты в векторной базе…", "tool")
                    try:
                        raw_result = await search_knowledge.ainvoke(args)
                    except Exception as exc:
                        logger.exception("chat: tool failed")
                        raw_result = json.dumps(
                            {"error": f"Ошибка инструмента: {exc}"},
                            ensure_ascii=False,
                        )

                try:
                    parsed = json.loads(raw_result)
                except (TypeError, json.JSONDecodeError):
                    parsed = {"error": "Некорректный ответ инструмента", "results": []}

                results = parsed.get("results") or []
                for source in results:
                    if isinstance(source, dict) and source.get("id"):
                        sources_by_id[str(source["id"])] = source

                error_text = parsed.get("error")
                yield {
                    "event": "tool_result",
                    "data": {
                        "id": call_id,
                        "name": name,
                        "ok": not bool(error_text),
                        "error": error_text,
                        "count": len(results),
                        "items": [
                            _source_meta(source)
                            for source in results
                            if isinstance(source, dict)
                        ],
                    },
                }

                conversation.append(
                    ToolMessage(
                        content=raw_result,
                        tool_call_id=call_id,
                        name=name,
                    )
                )

        if not research_text:
            research_text = next(
                (text for text in reversed(collected_text) if text),
                "",
            )

        sources = list(sources_by_id.values())
        yield {
            "event": "research",
            "data": {
                "text": research_text,
                "used_tool": used_tool,
                "sources": [_source_meta(source) for source in sources],
            },
        }
        yield {
            "event": "sources",
            "data": {"items": [_source_meta(source) for source in sources]},
        }

        yield _status("Редактор оформляет финальный ответ…", "editor")
        formatter = build_formatter_model(session_id=session_id)
        payload = build_formatter_payload(
            question=question,
            history=history_for_formatter,
            research=research_text,
            sources=sources,
        )
        formatter_messages = [
            SystemMessage(content=FORMATTER_SYSTEM_PROMPT),
            HumanMessage(content=payload),
        ]

        answer_parts: list[str] = []
        async for chunk in formatter.astream(formatter_messages):
            reasoning = message_reasoning(chunk)
            if reasoning:
                yield {
                    "event": "thought",
                    "data": {"phase": "editor", "delta": reasoning},
                }

            text = message_text(chunk)
            if text:
                answer_parts.append(text)
                yield {"event": "answer", "data": {"delta": text}}

            _add_usage(usage_total, message_usage(chunk))

        answer_text = "".join(answer_parts)
        if not answer_text:
            answer_text = research_text or "Не удалось сформировать ответ."
            yield {"event": "answer", "data": {"delta": answer_text}}

        evaluation = None
        if settings.eval_enabled and used_tool:
            yield _status("Проверяю ответ по базе знаний…", "eval")
            evaluation = await evaluate_answer(
                question=question,
                answer=answer_text,
                sources=sources,
                session_id=session_id,
            )
            yield {"event": "eval", "data": evaluation.model_dump()}

        yield {
            "event": "done",
            "data": {
                "lead_model": settings.llm_lead_model,
                "formatter_model": settings.llm_formatter_model,
                "eval_model": settings.eval_model,
                "elapsed_ms": int((time.monotonic() - started) * 1000),
                "used_tool": used_tool,
                "sources": [_source_meta(source) for source in sources],
                "usage": usage_total,
                "evaluation": evaluation.model_dump() if evaluation else None,
            },
        }
    except asyncio.CancelledError:
        raise
    except LLMNotConfigured as exc:
        yield {"event": "error", "data": {"message": str(exc)}}
    except Exception as exc:
        logger.exception("chat failed")
        yield {
            "event": "error",
            "data": {"message": f"Ошибка LLM-слоя: {type(exc).__name__}: {exc}"},
        }


async def complete_chat(request: ChatRequest) -> ChatResponse:
    answer_parts: list[str] = []
    research = ""
    sources: list[dict[str, object]] = []
    done: dict[str, Any] = {}
    evaluation: dict[str, Any] | None = None

    async for event in stream_chat_events(request):
        name = event["event"]
        data = event["data"]
        if name == "answer":
            answer_parts.append(str(data.get("delta", "")))
        elif name == "research":
            research = str(data.get("text", ""))
        elif name == "sources":
            sources = list(data.get("items") or [])
        elif name == "eval":
            evaluation = dict(data)
        elif name == "done":
            done = data
            evaluation = data.get("evaluation") or evaluation
        elif name == "error":
            raise ChatError(str(data.get("message", "Неизвестная ошибка LLM")))

    return ChatResponse(
        answer="".join(answer_parts),
        research=research,
        sources=[ChatSource(**source) for source in sources],
        lead_model=settings.llm_lead_model,
        formatter_model=settings.llm_formatter_model,
        elapsed_ms=int(done.get("elapsed_ms", 0)),
        used_tool=bool(done.get("used_tool", False)),
        usage=ChatUsage(**(done.get("usage") or {})),
        evaluation=EvalResult(**evaluation) if evaluation else None,
    )


async def chat_config() -> ChatConfigResponse:
    try:
        async with SessionFactory() as session:
            total = await chunk_count(session)
    except Exception:  # noqa: BLE001 - конфиг должен отвечать даже при недоступной БД
        total = 0
    return ChatConfigResponse(
        lead_model=settings.llm_lead_model,
        formatter_model=settings.llm_formatter_model,
        eval_model=settings.eval_model,
        eval_enabled=settings.eval_enabled,
        configured=bool(settings.resolved_llm_api_key),
        chunks=total,
    )
