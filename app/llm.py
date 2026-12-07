from __future__ import annotations

import logging
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI

from app.config import Settings, settings

logger = logging.getLogger(__name__)


class LLMNotConfigured(RuntimeError):
    pass


class ReasoningChatOpenAI(ChatOpenAI):
    """ChatOpenAI, сохраняющий reasoning_content из OpenAI-совместимых потоков.

    langchain-openai намеренно не извлекает `reasoning_content` (поле,
    которое используют DeepSeek/Qwen/Hy4-совместимые API). Наследник
    добавляет его в additional_kwargs, откуда LangChain собирает
    стандартный content block с type="reasoning".
    """

    def _convert_chunk_to_generation_chunk(  # type: ignore[override]
        self,
        chunk: dict,
        default_chunk_class: type,
        base_generation_info: dict | None,
    ):
        generation_chunk = super()._convert_chunk_to_generation_chunk(
            chunk, default_chunk_class, base_generation_info
        )
        if generation_chunk is None:
            return None

        choices = chunk.get("choices") or chunk.get("chunk", {}).get("choices") or []
        if not choices:
            return generation_chunk
        delta = choices[0].get("delta") or {}
        message = generation_chunk.message
        for field in ("reasoning_content", "reasoning", "thinking"):
            reasoning = delta.get(field)
            if not isinstance(reasoning, str) or not reasoning:
                continue
            previous = message.additional_kwargs.get(field, "")
            message.additional_kwargs[field] = (
                f"{previous}{reasoning}" if isinstance(previous, str) else reasoning
            )
        return generation_chunk


def _require_api_key(config: Settings) -> str:
    key = config.resolved_llm_api_key
    if not key:
        raise LLMNotConfigured(
            "Не задан OPENCODE_API_KEY. Добавьте ключ OpenCode Go в .env "
            "и пересоздайте API: docker compose up -d --force-recreate api"
        )
    return key


def _base_kwargs(config: Settings, *, role: str, session_id: str) -> dict[str, Any]:
    models = {
        "lead": config.llm_lead_model,
        "formatter": config.llm_formatter_model,
        "eval": config.eval_model,
        "summary": config.llm_summary_model,
        "query": config.llm_query_model,
    }
    is_eval = role == "eval"
    is_summary = role == "summary"
    is_query = role == "query"
    non_streaming = is_eval or is_summary or is_query
    kwargs: dict[str, Any] = {
        "model": models[role],
        "base_url": config.llm_base_url,
        "api_key": _require_api_key(config),
        "temperature": (
            0.0
            if is_query
            else (
                config.eval_temperature
                if is_eval
                else (0.2 if is_summary else config.llm_temperature)
            )
        ),
        "max_completion_tokens": (
            config.llm_query_max_output_tokens
            if is_query
            else (
                config.eval_max_output_tokens
                if is_eval
                else (
                    config.llm_summary_max_output_tokens
                    if is_summary
                    else config.llm_max_output_tokens
                )
            )
        ),
        "streaming": not non_streaming,
        "stream_usage": not non_streaming,
        "timeout": config.llm_request_timeout_seconds,
        "max_retries": 2,
    }
    if "opencode.ai" in config.llm_base_url:
        kwargs["default_headers"] = {"x-opencode-session": session_id}
    if is_eval:
        if config.eval_reasoning_effort:
            kwargs["reasoning_effort"] = config.eval_reasoning_effort
        return kwargs
    if is_summary:
        if config.llm_summary_reasoning_effort:
            kwargs["reasoning_effort"] = config.llm_summary_reasoning_effort
        return kwargs
    if is_query:
        if config.llm_query_reasoning_effort:
            kwargs["reasoning_effort"] = config.llm_query_reasoning_effort
        return kwargs
    effort = (
        config.llm_lead_reasoning_effort
        if role == "lead"
        else config.llm_formatter_reasoning_effort
    )
    if effort:
        kwargs["reasoning_effort"] = effort
    return kwargs


def _reasoning_enabled(effort: str | None) -> bool:
    if not effort:
        return False
    return effort.strip().lower() not in {"none", "off", "false", "0"}


def _ollama_kwargs(config: Settings, *, role: str) -> dict[str, Any]:
    models = {
        "lead": config.llm_lead_model,
        "formatter": config.llm_formatter_model,
        "eval": config.eval_model,
        "summary": config.llm_summary_model,
        "query": config.llm_query_model,
    }
    is_eval = role == "eval"
    is_summary = role == "summary"
    is_query = role == "query"
    if is_query:
        effort = config.llm_query_reasoning_effort
        num_predict = config.llm_query_max_output_tokens
        temperature = 0.0
    elif is_eval:
        effort = config.eval_reasoning_effort
        num_predict = config.eval_max_output_tokens
        temperature = config.eval_temperature
    elif is_summary:
        effort = config.llm_summary_reasoning_effort
        num_predict = config.llm_summary_max_output_tokens
        temperature = 0.2
    else:
        effort = (
            config.llm_lead_reasoning_effort
            if role == "lead"
            else config.llm_formatter_reasoning_effort
        )
        num_predict = config.llm_max_output_tokens
        temperature = config.llm_temperature

    kwargs: dict[str, Any] = {
        "model": models[role],
        "base_url": config.llm_ollama_base_url,
        "num_ctx": config.llm_num_ctx,
        "num_predict": num_predict,
        "temperature": temperature,
        "reasoning": _reasoning_enabled(effort),
        "keep_alive": config.llm_keep_alive,
        "validate_model_on_init": False,
    }
    if is_eval or is_query:
        kwargs["format"] = "json"
    return kwargs


def _build_model(
    config: Settings,
    *,
    role: str,
    session_id: str,
) -> BaseChatModel:
    if config.llm_provider.strip().lower() == "ollama":
        return ChatOllama(**_ollama_kwargs(config, role=role))
    return ReasoningChatOpenAI(**_base_kwargs(config, role=role, session_id=session_id))


def build_lead_model(config: Settings = settings, *, session_id: str) -> BaseChatModel:
    return _build_model(config, role="lead", session_id=session_id)


def build_formatter_model(config: Settings = settings, *, session_id: str) -> BaseChatModel:
    return _build_model(config, role="formatter", session_id=session_id)


def build_eval_model(config: Settings = settings, *, session_id: str) -> BaseChatModel:
    return _build_model(config, role="eval", session_id=session_id)


def build_summary_model(config: Settings = settings, *, session_id: str) -> BaseChatModel:
    return _build_model(config, role="summary", session_id=session_id)


def build_query_model(config: Settings = settings, *, session_id: str) -> BaseChatModel:
    return _build_model(config, role="query", session_id=session_id)


def message_text(message: Any) -> str:
    """Возвращает только текстовую часть сообщения/чанка, без reasoning."""
    text = getattr(message, "text", None)
    if isinstance(text, str):
        return text

    content = getattr(message, "content", None)
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type") == "text":
                value = block.get("text")
                if isinstance(value, str):
                    parts.append(value)
        return "".join(parts)
    return ""


def message_reasoning(message: Any) -> str:
    """Достаёт reasoning/thinking из стандартных content blocks или additional_kwargs."""
    blocks = getattr(message, "content_blocks", None) or []
    for block in blocks:
        if isinstance(block, dict) and block.get("type") == "reasoning":
            value = block.get("reasoning") or block.get("text")
            if isinstance(value, str) and value:
                return value

    extra = getattr(message, "additional_kwargs", None) or {}
    for key in ("reasoning_content", "reasoning", "thinking"):
        value = extra.get(key)
        if isinstance(value, str) and value:
            return value
    return ""


def message_usage(message: Any) -> dict[str, int] | None:
    usage = getattr(message, "usage_metadata", None)
    if isinstance(usage, dict):
        return {key: int(value) for key, value in usage.items() if isinstance(value, int)}
    return None
