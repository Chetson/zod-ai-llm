from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from app.config import Settings, settings
from app.llm import build_query_model, message_reasoning, message_text
from app.prompts import QUERY_ANALYZER_PROMPT, build_query_analyzer_payload

logger = logging.getLogger(__name__)

DEFAULT_CLARIFICATION = (
    "Уточните, пожалуйста, что именно вы хотите узнать о Zod: "
    "конкретный метод/тип, ошибку валидации или пример использования?"
)


@dataclass
class QueryPlan:
    clear: bool = True
    needs_retrieval: bool = True
    search_query: str = ""
    clarifying_question: str = ""
    options: list[str] = field(default_factory=list)
    reason: str = ""

    @property
    def needs_clarification(self) -> bool:
        return not self.clear


def _extract_json(raw: str) -> dict[str, Any]:
    text = raw.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
        text = text.strip()
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("В ответе анализатора нет JSON")
    payload = json.loads(text[start : end + 1])
    if not isinstance(payload, dict):
        raise TypeError("Анализатор вернул не JSON-объект")
    return payload


def parse_query_plan(raw: str, question: str) -> QueryPlan:
    payload = _extract_json(raw)
    clear = payload.get("clear", True)
    if isinstance(clear, str):
        clear = clear.strip().lower() == "true"
    clear = bool(clear)

    needs_retrieval = payload.get("needs_retrieval", True)
    if isinstance(needs_retrieval, str):
        needs_retrieval = needs_retrieval.strip().lower() == "true"
    needs_retrieval = bool(needs_retrieval) and clear

    search_query = str(payload.get("search_query") or "").strip()
    if not needs_retrieval:
        search_query = ""
    if not search_query and clear and needs_retrieval:
        search_query = question.strip()
    search_query = search_query[:300]

    clarifying = str(payload.get("clarifying_question") or "").strip()
    options = payload.get("options") or []
    if not isinstance(options, list):
        options = []
    options = [str(option).strip() for option in options if str(option).strip()][:3]

    if not clear and not clarifying:
        clarifying = DEFAULT_CLARIFICATION

    return QueryPlan(
        clear=clear,
        needs_retrieval=needs_retrieval,
        search_query=search_query,
        clarifying_question=clarifying,
        options=options,
        reason=str(payload.get("reason") or "").strip(),
    )


def deterministic_query_issue(question: str) -> str | None:
    text = " ".join(question.split())
    if len(text) < 2:
        return "Уточните, пожалуйста, что вы хотите узнать о Zod?"
    if not re.search(r"[A-Za-zА-Яа-я0-9]", text):
        return "Не удалось понять вопрос. Напишите, что именно вы хотите узнать о Zod?"
    if re.fullmatch(r"(.)\1{5,}", text):
        return "Похоже, запрос содержит случайные символы. Уточните вопрос о Zod?"
    return None


async def plan_query(
    *,
    question: str,
    history: list[dict[str, str]],
    summary: str,
    session_id: str,
    config: Settings = settings,
) -> QueryPlan:
    issue = deterministic_query_issue(question)
    if issue:
        return QueryPlan(
            clear=False,
            needs_retrieval=False,
            clarifying_question=issue,
            reason="Сработала детерминированная проверка ввода",
        )

    try:
        model = build_query_model(config, session_id=session_id)
        response = await model.ainvoke(
            [
                SystemMessage(content=QUERY_ANALYZER_PROMPT),
                HumanMessage(
                    content=build_query_analyzer_payload(question, history, summary)
                ),
            ]
        )
        raw = message_text(response).strip()
        if not raw:
            raw = message_reasoning(response)
        return parse_query_plan(raw, question)
    except Exception:
        logger.exception("query plan failed")
        return QueryPlan(
            clear=True,
            needs_retrieval=True,
            search_query=question.strip(),
            reason="Анализатор недоступен, использую исходный запрос",
        )
