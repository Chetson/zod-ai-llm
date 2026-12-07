from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class ScopeDecision:
    language: str
    label: str


_RULES: list[tuple[re.Pattern[str], str, str]] = [
    (
        re.compile(
            r"(?:\bpython\b|\bпитон\w*|\bпайтон\w*|fast\s*api|\bdjango\b|\bflask\b|"
            r"\bpydantic\b|\bpypi\b|pip\s+install)",
            re.IGNORECASE,
        ),
        "python",
        "Python/FastAPI",
    ),
    (
        re.compile(r"(?:\bjava\b|\bkotlin\b|\bspring\s+boot\b|\bspring\b)", re.IGNORECASE),
        "java",
        "Java/Kotlin",
    ),
    (
        re.compile(r"(?:\bgolang\b|\bgo\s+fiber\b|\bgo\s+gin\b)", re.IGNORECASE),
        "go",
        "Go",
    ),
    (
        re.compile(r"(?:\brust\b|\bcargo\b)", re.IGNORECASE),
        "rust",
        "Rust",
    ),
    (
        re.compile(r"(?:\bphp\b|\blaravel\b|\bsymfony\b)", re.IGNORECASE),
        "php",
        "PHP",
    ),
    (
        re.compile(r"(?:\bruby\b|\brails\b)", re.IGNORECASE),
        "ruby",
        "Ruby",
    ),
    (
        re.compile(r"(?:\bc#\b|\bcsharp\b|\.net\b|\bdotnet\b|\basp\.net\b)", re.IGNORECASE),
        "csharp",
        "C#/.NET",
    ),
    (
        re.compile(r"(?:\bswift\b)", re.IGNORECASE),
        "swift",
        "Swift",
    ),
    (
        re.compile(r"(?:\bdart\b|\bflutter\b)", re.IGNORECASE),
        "dart",
        "Dart/Flutter",
    ),
    (
        re.compile(r"(?:\bc\+\+\b|\bcpp\b)", re.IGNORECASE),
        "cpp",
        "C++",
    ),
    (
        re.compile(r"(?:\belixir\b)", re.IGNORECASE),
        "elixir",
        "Elixir",
    ),
]


def build_web_query(question: str, decision: ScopeDecision) -> str:
    text = question.lower()
    if decision.language == "python":
        if "pydantic" in text or "пидантик" in text or "аналог" in text:
            return "Zod vs Pydantic Python TypeScript validation"
        if "fastapi" in text or "фастапи" in text:
            return "Zod FastAPI Python integration validation"
        return "Zod Python Pydantic TypeScript validation"
    return f"Zod {decision.label} validation library equivalent"


def detect_out_of_scope(question: str) -> ScopeDecision | None:
    """Zod — TS/JS-библиотека; для других языков отвечаем детерминированно."""
    text = question.lower()
    for pattern, language, label in _RULES:
        if pattern.search(text):
            return ScopeDecision(language=language, label=label)
    return None
