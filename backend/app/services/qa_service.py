"""QA service — Phase 3: « Demande à ton rapport ».

Deterministic intent matching grounded on the report's metrics_json.
The service NEVER invents a number — it only reports values that already
exist in the persisted metrics. If no intent matches, it falls back to a
helpful "here is what I know about this report" message and lets the LLM
(if configured) take over via ai_service.
"""
from __future__ import annotations

import re
from typing import Any

from app.core.config import settings
from app.core.logging import get_logger

log = get_logger(__name__)

# ---------- helpers ---------------------------------------------------------

_FR_NUM_FORMAT = "fr"

_KW = {
    "max":    [r"\bmax(imum)?\b", r"\bhighest\b", r"\bbiggest\b", r"\bplus haut", r"\bplus \xe9lev\xe9"],
    "min":    [r"\bmin(imum)?\b", r"\blowest\b", r"\bsmallest\b", r"\bplus bas", r"\bplus faible"],
    "mean":   [r"\baverage\b", r"\bmean\b", r"\bmoyenne\b"],
    "median": [r"\bmedian\b", r"\bm\xe9diane\b"],
    "sum":    [r"\btotal\b", r"\bsum\b", r"\bsomme\b", r"\bcumul"],
    "rows":   [r"how many (rows|records|entries)", r"combien.*(lignes|enregistrements)", r"\brow count\b", r"nombre de lignes"],
    "top":    [r"\btop\b", r"\bbest\b", r"\bmeilleur", r"\bbiggest\b"],
    "why":    [r"\bwhy\b", r"\bpourquoi\b"],
    "delta":  [r"\bcompare\b", r"\bchange\b", r"\bevolution\b", r"\b\xe9volution\b", r"\bvs\b", r"\bversus\b"],
}


def _has(q: str, key: str) -> bool:
    return any(re.search(p, q) for p in _KW[key])


def _fmt(v: float | int | None) -> str:
    if v is None:
        return "—"
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    if isinstance(v, int):
        return f"{v:,}".replace(",", " ")
    return f"{v:,.2f}".replace(",", " ").replace(".", ",")


def _find_column(q: str, columns: list[str]) -> str | None:
    """Match a column name in the question (case insensitive, longest first)."""
    ql = q.lower()
    for c in sorted(columns, key=len, reverse=True):
        if c.lower() in ql:
            return c
    return None


# ---------- main entry ------------------------------------------------------

def answer_question(report: Any, question: str) -> dict[str, Any]:
    """Answer `question` using `report.metrics_json` and `report.ai_summary_json`.

    Returns: {answer, evidence, source}
    """
    q = question.strip().lower()
    metrics: dict[str, Any] = report.metrics_json or {}
    summary: dict[str, Any] = report.ai_summary_json or {}

    columns: list[str] = metrics.get("columns") or []
    numeric: dict[str, dict[str, float]] = metrics.get("numeric_summary") or {}
    cats: dict[str, list[dict[str, Any]]] = metrics.get("top_categories") or {}
    deltas: dict[str, dict[str, Any]] = metrics.get("deltas") or {}
    actions: list[dict[str, Any]] = summary.get("actions") or []

    col = _find_column(q, columns)

    # 1. row count -----------------------------------------------------------
    if _has(q, "rows"):
        rc = metrics.get("row_count")
        return {
            "answer": f"Le rapport couvre **{_fmt(rc)} lignes** sur {len(columns)} colonnes.",
            "evidence": {"intent": "row_count", "value": rc, "columns_total": len(columns)},
            "source": "deterministic",
        }

    # 2. why / explanation → reuse top action --------------------------------
    if _has(q, "why") and actions:
        a = actions[0]
        ev = a.get("evidence") or {}
        return {
            "answer": f"**{a.get('title', '')}** — {a.get('why', '')}",
            "evidence": {"intent": "why", "action": a.get("title"), "severity": a.get("severity"), **ev},
            "source": "deterministic",
        }

    # 3. evolution / vs previous --------------------------------------------
    if _has(q, "delta") and deltas:
        target = col or next(iter(deltas), None)
        if target and target in deltas:
            d = deltas[target]
            dp = d.get("delta_pct")
            sign = "+" if (dp or 0) >= 0 else ""
            return {
                "answer": f"Pour **{target}**, la somme passe de {_fmt(d.get('previous'))} à "
                          f"{_fmt(d.get('current'))} ({sign}{_fmt(dp)} %).",
                "evidence": {"intent": "delta", "column": target, **d},
                "source": "deterministic",
            }

    # 4. top / best category --------------------------------------------------
    if _has(q, "top"):
        # if a numeric column is mentioned and a categorical exists, sort by count
        target_cat = col if col in cats else next(iter(cats), None)
        if target_cat and cats.get(target_cat):
            top = cats[target_cat][:3]
            joined = ", ".join(f"{t['value']} ({_fmt(t['count'])})" for t in top)
            return {
                "answer": f"Top **{target_cat}** : {joined}.",
                "evidence": {"intent": "top", "column": target_cat, "values": top},
                "source": "deterministic",
            }

    # 5. numeric stats on a specific column ----------------------------------
    if col and col in numeric:
        stat_key = None
        for k in ("max", "min", "mean", "median", "sum"):
            if _has(q, k):
                stat_key = k
                break
        if stat_key:
            v = numeric[col].get(stat_key)
            label = {"max": "maximum", "min": "minimum", "mean": "moyenne",
                     "median": "médiane", "sum": "somme"}[stat_key]
            return {
                "answer": f"La **{label}** de `{col}` est **{_fmt(v)}**.",
                "evidence": {"intent": stat_key, "column": col, "value": v,
                             "all_stats": numeric[col]},
                "source": "deterministic",
            }
        # No stat keyword but column matched → give the full numeric profile
        return {
            "answer": f"Pour **{col}** : somme = {_fmt(numeric[col].get('sum'))}, "
                      f"moyenne = {_fmt(numeric[col].get('mean'))}, "
                      f"min = {_fmt(numeric[col].get('min'))}, "
                      f"max = {_fmt(numeric[col].get('max'))}.",
            "evidence": {"intent": "column_profile", "column": col, "stats": numeric[col]},
            "source": "deterministic",
        }

    # 6. global stat without column → answer for the first numeric column ----
    for stat_key in ("sum", "mean", "max", "min", "median"):
        if _has(q, stat_key) and numeric:
            target = next(iter(numeric))
            v = numeric[target].get(stat_key)
            return {
                "answer": f"Sur la colonne `{target}`, le **{stat_key}** vaut **{_fmt(v)}**.",
                "evidence": {"intent": stat_key, "column": target, "value": v,
                             "note": "no_column_in_question_picked_first_numeric"},
                "source": "deterministic",
            }

    # 7. AI fallback ---------------------------------------------------------
    if settings.OPENAI_API_KEY:
        try:
            from app.services.ai_service import answer_with_ai  # lazy import
            return answer_with_ai(report, question)
        except Exception as e:  # noqa: BLE001
            log.warning("ai_qa_failed", error=str(e))

    # 8. graceful fallback ---------------------------------------------------
    available = ", ".join(columns[:8]) or "—"
    return {
        "answer": ("Je n'ai pas trouvé de réponse directe dans les métriques. "
                   f"Colonnes disponibles : {available}. "
                   "Essaye par exemple « somme de revenue », « top region » ou « pourquoi ? »."),
        "evidence": {"intent": "fallback", "available_columns": columns},
        "source": "deterministic",
    }
