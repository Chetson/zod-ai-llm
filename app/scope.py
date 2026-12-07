from __future__ import annotations

import re
from dataclasses import dataclass

PYTHON_ANSWER = """Нет. Zod — библиотека для **TypeScript и JavaScript** (Node.js и браузеры). Официальной версии для Python нет: `pip install zod` и `from zod import ...` не являются официальным Zod и не описаны в его документации.

Для FastAPI используйте **Pydantic** — он уже интегрирован в FastAPI и решает задачу валидации данных. Если нужно переиспользовать Zod-схемы на стороне Python, экспортируйте JSON Schema через `z.toJSONSchema()` и валидируйте её в Python (например, через Pydantic или JSON Schema).

Официальная документация: https://zod.dev
"""

GENERIC_ANSWER = """Нет. Zod написан для **TypeScript и JavaScript**; официальной реализации для {label} нет. Для {label} используйте нативную библиотеку валидации.

Если нужно передавать схемы между TypeScript и {label}, экспортируйте JSON Schema через `z.toJSONSchema()` и используйте её на другой стороне.

Официальная документация: https://zod.dev
"""


@dataclass(frozen=True)
class ScopeDecision:
    language: str
    label: str
    answer: str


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


def detect_out_of_scope(question: str) -> ScopeDecision | None:
    """Zod — TS/JS-библиотека; для других языков отвечаем детерминированно."""
    text = question.lower()
    for pattern, language, label in _RULES:
        if pattern.search(text):
            answer = PYTHON_ANSWER if language == "python" else GENERIC_ANSWER.format(
                label=label
            )
            return ScopeDecision(language=language, label=label, answer=answer)
    return None
