from __future__ import annotations

import json
import logging
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from app.config import Settings, settings
from app.llm import build_eval_model, message_reasoning, message_text
from app.prompts import EVAL_SYSTEM_PROMPT, build_eval_payload
from app.schemas import EvalResult

logger = logging.getLogger(__name__)


class EvalParseError(ValueError):
    pass


def parse_eval_verdict(raw: str) -> dict[str, Any]:
    """Разбирает JSON-вердикт, допуская ```json-обёртку и текст вокруг."""
    text = raw.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
        text = text.strip()
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise EvalParseError("В ответе eval-модели нет JSON-объекта")
    try:
        payload = json.loads(text[start : end + 1])
    except json.JSONDecodeError as exc:
        raise EvalParseError(f"Некорректный JSON от eval-модели: {exc}") from exc

    if not isinstance(payload, dict):
        raise EvalParseError("Eval-модель вернула не JSON-объект")

    grounded = payload.get("grounded")
    if isinstance(grounded, str):
        grounded = grounded.strip().lower() == "true"
    if not isinstance(grounded, bool):
        raise EvalParseError("В JSON отсутствует boolean-поле grounded")

    try:
        confidence = float(payload.get("confidence", 0.0))
    except (TypeError, ValueError):
        confidence = 0.0
    confidence = max(0.0, min(1.0, confidence))

    claims = payload.get("unsupported_claims") or []
    if not isinstance(claims, list):
        claims = [str(claims)]
    claims = [str(claim).strip() for claim in claims if str(claim).strip()][:10]

    reason = payload.get("reason")
    return {
        "grounded": grounded,
        "confidence": confidence,
        "unsupported_claims": claims,
        "reason": str(reason).strip() if reason else "",
    }


def verdict_to_result(
    verdict: dict[str, Any],
    *,
    model: str,
    min_confidence: float,
) -> EvalResult:
    grounded = bool(verdict["grounded"])
    confidence = float(verdict["confidence"])
    claims = list(verdict["unsupported_claims"])
    passed = grounded and confidence >= min_confidence and not claims
    return EvalResult(
        checked=True,
        passed=passed,
        grounded=grounded,
        confidence=confidence,
        unsupported_claims=claims,
        reason=str(verdict.get("reason") or ""),
        model=model,
    )


async def evaluate_answer(
    *,
    question: str,
    answer: str,
    sources: list[dict[str, object]],
    session_id: str,
    config: Settings = settings,
) -> EvalResult:
    if not config.eval_enabled:
        return EvalResult(
            checked=False,
            reason="Eval-слой отключён",
            model=config.eval_model,
        )
    if not answer.strip():
        return EvalResult(
            checked=False,
            reason="Пустой ответ",
            model=config.eval_model,
        )

    try:
        model = build_eval_model(config, session_id=session_id)
        messages = [
            SystemMessage(content=EVAL_SYSTEM_PROMPT),
            HumanMessage(
                content=build_eval_payload(
                    question=question,
                    answer=answer,
                    sources=sources,
                    max_sources=config.eval_max_sources,
                    max_chars=config.eval_source_chars,
                )
            ),
        ]
        response = await model.ainvoke(messages)
        raw = message_text(response)
        if not raw.strip():
            raw = message_reasoning(response)
        verdict = parse_eval_verdict(raw)
        return verdict_to_result(
            verdict,
            model=config.eval_model,
            min_confidence=config.eval_min_confidence,
        )
    except Exception as exc:
        logger.exception("eval failed")
        return EvalResult(
            checked=False,
            reason="Не удалось проверить ответ",
            error=f"{type(exc).__name__}: {exc}",
            model=config.eval_model,
        )
