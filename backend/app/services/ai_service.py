"""LLM client abstraction + structured executive-summary generation.

The LLM never receives raw rows. It receives:
  - schema summary
  - pre-computed metrics
and returns a strictly-shaped JSON object.
"""
from __future__ import annotations

import json
from typing import Any, Protocol

from app.core.config import settings
from app.core.logging import get_logger

log = get_logger(__name__)


SYSTEM_PROMPT = (
    "You are an operational analyst for SMEs. You generate concise, factual "
    "executive summaries for managers. You NEVER invent numbers. You only "
    "describe what the provided metrics and pre-computed actions show. If data "
    "is insufficient, say so. Each action you receive already carries its own "
    "deterministic 'why' (evidence). Do NOT re-compute numbers — narrate them. "
    "Output STRICT JSON with this shape:\n"
    "{\n"
    '  "headline": str (max 140 chars),\n'
    '  "key_points": list[str] (3-6 items),\n'
    '  "risks": list[str] (0-4 items),\n'
    '  "recommendations": list[str] (0-4 items)\n'
    "}\n"
    "No markdown, no commentary, JSON only."
)


class LLMClient(Protocol):
    def complete_json(self, system: str, user: str) -> dict[str, Any]: ...


class OpenAIClient:
    def __init__(self, api_key: str, model: str):
        from openai import OpenAI
        self._client = OpenAI(api_key=api_key)
        self._model = model

    def complete_json(self, system: str, user: str) -> dict[str, Any]:
        resp = self._client.chat.completions.create(
            model=self._model,
            temperature=0.2,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        content = resp.choices[0].message.content or "{}"
        return json.loads(content)


class FallbackClient:
    """Used when no LLM key is configured or LLM repeatedly fails.

    Produces a useful summary from the deterministic actions so the report
    is never empty even without an LLM.
    """

    def complete_json(self, system: str, user: str) -> dict[str, Any]:  # noqa: ARG002
        try:
            payload = json.loads(user)
        except Exception:  # noqa: BLE001
            payload = {}
        actions = payload.get("actions") or []
        ds_name = payload.get("dataset_name") or "ce jeu de données"

        criticals = [a for a in actions if a.get("severity") == "critical"]
        warnings = [a for a in actions if a.get("severity") == "warning"]
        goods = [a for a in actions if a.get("severity") == "good"]
        infos = [a for a in actions if a.get("severity") == "info"]

        if criticals:
            headline = f"{len(criticals)} alerte(s) critique(s) détectée(s) sur {ds_name}."
        elif warnings:
            headline = f"{len(warnings)} point(s) de vigilance sur {ds_name}."
        elif goods:
            headline = f"Indicateurs stables ou favorables sur {ds_name}."
        else:
            headline = f"Rapport opérationnel — {ds_name}."

        key_points = [a["title"] for a in (criticals + warnings + goods)[:6]] or [
            a.get("title", "Indicateur") for a in infos[:3]
        ] or ["Métriques calculées — voir le tableau ci-dessous."]

        risks = [a["title"] for a in (criticals + warnings)[:4]]
        recommendations = [a["suggested"] for a in (criticals + warnings + goods)[:4] if a.get("suggested")]

        return {
            "headline": headline,
            "key_points": key_points,
            "risks": risks,
            "recommendations": recommendations,
        }


def get_llm_client() -> LLMClient:
    if settings.LLM_PROVIDER == "openai" and settings.OPENAI_API_KEY:
        try:
            return OpenAIClient(settings.OPENAI_API_KEY, settings.OPENAI_MODEL)
        except Exception as e:  # noqa: BLE001
            log.warning("llm_init_failed", error=str(e))
    return FallbackClient()


def _validate_summary(obj: Any) -> dict[str, Any]:
    if not isinstance(obj, dict):
        raise ValueError("not_an_object")
    headline = str(obj.get("headline", ""))[:140]
    key_points = [str(x)[:300] for x in (obj.get("key_points") or [])][:6]
    risks = [str(x)[:300] for x in (obj.get("risks") or [])][:4]
    recommendations = [str(x)[:300] for x in (obj.get("recommendations") or [])][:4]
    if not headline or not key_points:
        raise ValueError("missing_fields")
    return {
        "headline": headline,
        "key_points": key_points,
        "risks": risks,
        "recommendations": recommendations,
    }


def generate_summary(
    metrics: dict[str, Any],
    dataset_name: str,
    actions: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    client = get_llm_client()
    user_payload = {
        "dataset_name": dataset_name,
        "metrics": metrics,
        "actions": actions or [],
        "instruction": (
            "Summarize what this dataset reveals about the business. "
            "Use only the figures and actions provided. Each action already has "
            "its own deterministic 'why' — incorporate the reasoning, do not "
            "fabricate numbers. Be specific."
        ),
    }
    user = json.dumps(user_payload, ensure_ascii=False)

    for attempt in range(2):
        try:
            raw = client.complete_json(SYSTEM_PROMPT, user)
            return _validate_summary(raw)
        except Exception as e:  # noqa: BLE001
            log.warning("llm_attempt_failed", attempt=attempt, error=str(e))

    return FallbackClient().complete_json(SYSTEM_PROMPT, user)


# ---------- Phase 3 · QA -----------------------------------------------------

QA_SYSTEM = (
    "You are AyudAI, a careful business analyst. Answer the user's question "
    "in 1-3 short sentences using ONLY the figures present in the JSON payload. "
    "Never invent numbers. If the figure is not present, say so and suggest a "
    "related metric the user could ask about. Reply in the same language as "
    "the question. Output JSON: {\"answer\": str}."
)


def answer_with_ai(report: Any, question: str) -> dict[str, Any]:
    """LLM fallback for QA. Sandbox: only metrics_json + ai_summary_json + question."""
    client = get_llm_client()
    payload = {
        "question": question,
        "metrics": report.metrics_json or {},
        "summary": report.ai_summary_json or {},
    }
    raw = client.complete_json(QA_SYSTEM, json.dumps(payload, ensure_ascii=False))
    answer = (raw or {}).get("answer") or "—"
    return {
        "answer": str(answer)[:1500],
        "evidence": {"intent": "ai_fallback"},
        "source": "ai",
    }
