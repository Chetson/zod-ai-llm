from __future__ import annotations

from app.prompts import build_query_analyzer_payload
from app.query import deterministic_query_issue, parse_query_plan


def test_parse_query_plan_clear() -> None:
    plan = parse_query_plan(
        """```json
        {
          "clear": true,
          "needs_retrieval": true,
          "search_query": "Zod z.object extend optional",
          "clarifying_question": "",
          "options": [],
          "reason": "Технический вопрос"
        }
        ```""",
        "Как расширить объект?",
    )
    assert plan.clear is True
    assert plan.needs_retrieval is True
    assert plan.search_query == "Zod z.object extend optional"
    assert plan.needs_clarification is False


def test_parse_query_plan_ambiguous() -> None:
    plan = parse_query_plan(
        """{
          "clear": false,
          "needs_retrieval": false,
          "search_query": "",
          "clarifying_question": "Что именно не работает?",
          "options": ["Валидация объекта", "Ошибка TypeScript"],
          "reason": "Нет деталей"
        }""",
        "ошибка?",
    )
    assert plan.clear is False
    assert plan.needs_clarification is True
    assert plan.clarifying_question == "Что именно не работает?"
    assert plan.options == ["Валидация объекта", "Ошибка TypeScript"]


def test_deterministic_check_catches_gibberish() -> None:
    assert deterministic_query_issue("ыыыыыы") is not None
    assert deterministic_query_issue("????") is not None
    assert deterministic_query_issue("Как расширить объект?") is None


def test_query_payload_contains_history_and_question() -> None:
    payload = build_query_analyzer_payload(
        "А как это сделать?",
        [
            {"role": "user", "content": "Как расширить объект?"},
            {"role": "assistant", "content": "Через .extend()."},
        ],
        "Обсуждали .extend().",
    )
    assert "А как это сделать?" in payload
    assert "Как расширить объект?" in payload
    assert ".extend()" in payload
