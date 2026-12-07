from __future__ import annotations

from app.eval import deterministic_grounding_claims
from app.scope import build_web_query, detect_out_of_scope


def test_python_question_is_out_of_scope() -> None:
    decision = detect_out_of_scope(
        "Можно ли использовать Zod валидацию с FastAPI на Python?"
    )
    assert decision is not None
    assert decision.language == "python"
    assert decision.label == "Python/FastAPI"
    query = build_web_query("Является ли ЗОД аналогом Пидантика на Пайтоне?", decision)
    assert "Pydantic" in query
    assert "TypeScript" in query


def test_typescript_question_is_in_scope() -> None:
    assert detect_out_of_scope("Как расширить z.object в TypeScript?") is None
    assert detect_out_of_scope("Что делает safeParse в Zod?") is None


def test_deterministic_eval_catches_python_hallucination() -> None:
    claims = deterministic_grounding_claims(
        answer=(
            "Установите `pip install fastapi zod`, затем используйте "
            "`from zod import z` и `z.object({...})`."
        ),
        sources=[
            {
                "content": (
                    "Zod — TypeScript-first библиотека. Пример: "
                    "const User = z.object({ name: z.string() });"
                )
            }
        ],
    )
    assert claims


def test_deterministic_eval_ignores_typescript_answer() -> None:
    claims = deterministic_grounding_claims(
        answer=(
            "Используйте `z.object({ name: z.string() })` и `.safeParse(data)`."
        ),
        sources=[{"content": "Zod — TypeScript-first библиотека."}],
    )
    assert claims == []


def test_deterministic_eval_ignores_python_when_sources_mention_it() -> None:
    claims = deterministic_grounding_claims(
        answer="Для FastAPI используйте Pydantic.",
        sources=[{"content": "В Python/FastAPI обычно используют Pydantic."}],
    )
    assert claims == []
