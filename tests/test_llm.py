from __future__ import annotations

from langchain_core.messages import AIMessageChunk

from app.llm import ReasoningChatOpenAI, message_reasoning, message_text
from app.prompts import build_formatter_payload


def test_message_reasoning_from_additional_kwargs() -> None:
    chunk = AIMessageChunk(
        content="",
        additional_kwargs={"reasoning_content": "проверяю факты"},
    )
    assert message_reasoning(chunk) == "проверяю факты"


def test_message_text_ignores_reasoning() -> None:
    chunk = AIMessageChunk(
        content="Ответ",
        additional_kwargs={"reasoning_content": "рассуждение"},
    )
    assert message_text(chunk) == "Ответ"


def test_reasoning_chat_openai_extracts_stream_field() -> None:
    model = ReasoningChatOpenAI(model="test", api_key="test")
    chunk = {
        "choices": [
            {
                "delta": {
                    "role": "assistant",
                    "reasoning_content": "думаю",
                }
            }
        ]
    }
    generation = model._convert_chunk_to_generation_chunk(
        chunk, AIMessageChunk, None
    )
    assert generation is not None
    assert generation.message.additional_kwargs["reasoning_content"] == "думаю"
    assert message_reasoning(generation.message) == "думаю"


def test_formatter_payload_contains_question_and_sources() -> None:
    payload = build_formatter_payload(
        question="Что такое safeParse?",
        history=[{"role": "user", "content": "привет"}],
        research="safeParse возвращает результат",
        sources=[
            {
                "title": "Базовое использование",
                "section": "Обработка ошибок",
                "source": "https://zod.dev/basics",
                "document_path": "knowledge/01-getting-started/basics.md",
                "content": "const result = schema.safeParse(data);",
            }
        ],
    )
    assert "Что такое safeParse?" in payload
    assert "https://zod.dev/basics" in payload
    assert "safeParse возвращает результат" in payload
