from __future__ import annotations

import pytest

from app.eval import EvalParseError, parse_eval_verdict, verdict_to_result
from app.prompts import build_eval_payload


def test_parse_eval_verdict_with_code_fence() -> None:
    raw = """```json
    {
      "grounded": true,
      "confidence": 0.91,
      "unsupported_claims": [],
      "reason": "Всё подтверждено"
    }
    ```"""
    verdict = parse_eval_verdict(raw)
    assert verdict["grounded"] is True
    assert verdict["confidence"] == 0.91
    assert verdict["unsupported_claims"] == []


def test_parse_eval_verdict_with_surrounding_text() -> None:
    raw = 'Вот результат: {"grounded": false, "confidence": 0.3, "unsupported_claims": ["метод .foo()"], "reason": "нет в источниках"}'
    verdict = parse_eval_verdict(raw)
    assert verdict["grounded"] is False
    assert verdict["unsupported_claims"] == ["метод .foo()"]


def test_parse_eval_verdict_requires_json() -> None:
    with pytest.raises(EvalParseError):
        parse_eval_verdict("no json here")


def test_verdict_passes_only_without_claims_and_high_confidence() -> None:
    passed = verdict_to_result(
        {
            "grounded": True,
            "confidence": 0.9,
            "unsupported_claims": [],
            "reason": "",
        },
        model="judge",
        min_confidence=0.65,
    )
    assert passed.checked is True
    assert passed.passed is True

    failed = verdict_to_result(
        {
            "grounded": True,
            "confidence": 0.9,
            "unsupported_claims": ["выдуманный параметр"],
            "reason": "",
        },
        model="judge",
        min_confidence=0.65,
    )
    assert failed.passed is False

    low_confidence = verdict_to_result(
        {
            "grounded": True,
            "confidence": 0.4,
            "unsupported_claims": [],
            "reason": "",
        },
        model="judge",
        min_confidence=0.65,
    )
    assert low_confidence.passed is False


def test_eval_payload_contains_answer_and_fragments() -> None:
    payload = build_eval_payload(
        question="Что такое safeParse?",
        answer="safeParse возвращает объект с success.",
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
    assert "safeParse возвращает объект" in payload
    assert "https://zod.dev/basics" in payload
