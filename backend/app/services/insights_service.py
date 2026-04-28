"""Deterministic insights engine — Phase 1 of the impact roadmap.

Transforms raw metrics into actionable items by:
  - Comparing the current report's metrics against the previous report
    of the same dataset (if any).
  - Applying threshold-based rules to flag growth, decline, or stability.

Every Action carries an Evidence object that traces WHY it was raised:
  which columns, which metric, what comparison, what value.

Numbers are computed deterministically here. The LLM never invents them —
it only narrates around them.
"""
from __future__ import annotations

from typing import Any, Literal

from app.services.insight_profiles import InsightProfile, get_profile


# -- Default threshold rules (overridden by profile) --------------------------

WARN_PCT = 10.0       # ≥ 10% delta → warning
CRITICAL_PCT = 25.0   # ≥ 25% delta → critical
STABLE_PCT = 2.0      # |Δ| ≤ 2%   → stable / info

# Heuristic: column names that suggest "cost-like" semantics where INCREASES are bad.
COST_HINTS = ("cost", "coût", "cout", "expense", "dépense", "depense", "spend", "frais", "delay", "délai", "delai", "duration", "durée", "duree", "time", "temps", "lead_time", "downtime")

# Heuristic: column names that suggest "revenue-like" semantics where INCREASES are good.
REVENUE_HINTS = ("revenue", "chiffre", "ca", "sales", "ventes", "profit", "marge", "margin", "income", "recette", "throughput", "volume")


Severity = Literal["info", "warning", "critical", "good"]


def _looks_like(col: str, hints: tuple[str, ...]) -> bool:
    c = col.lower()
    return any(h in c for h in hints)


def _semantic_direction(col: str, profile: InsightProfile | None = None) -> Literal["cost", "revenue", "neutral"]:
    cost_hints = COST_HINTS + (profile.cost_hints if profile else ())
    revenue_hints = REVENUE_HINTS + (profile.revenue_hints if profile else ())
    if _looks_like(col, cost_hints):
        return "cost"
    if _looks_like(col, revenue_hints):
        return "revenue"
    return "neutral"


def _pct_change(current: float, previous: float) -> float | None:
    if previous == 0:
        return None
    return (current - previous) / abs(previous) * 100.0


def _fmt_pct(p: float) -> str:
    sign = "+" if p >= 0 else ""
    return f"{sign}{p:.1f}%"


def _build_action_for_column(
    column: str,
    current_sum: float,
    previous_sum: float | None,
    pct: float | None,
    profile: InsightProfile | None = None,
) -> dict[str, Any] | None:
    """Build an action for a given numeric column based on Δ vs previous."""
    direction = _semantic_direction(column, profile)
    stable_pct = profile.stable_pct if profile else STABLE_PCT
    warn_pct = profile.warn_pct if profile else WARN_PCT
    critical_pct = profile.critical_pct if profile else CRITICAL_PCT

    # No previous baseline — emit a neutral "info" action describing the level.
    if previous_sum is None or pct is None:
        return {
            "severity": "info",
            "title": f"{column} — niveau actuel : {current_sum:,.2f}",
            "why": "Aucune période de référence disponible pour comparer cette colonne.",
            "suggested": "Importer un historique pour activer la comparaison automatique.",
            "evidence": {
                "columns": [column],
                "metric": "sum",
                "comparison": "no_previous",
                "value": current_sum,
                "previous": None,
                "delta_pct": None,
                "unit": "",
            },
        }

    abs_pct = abs(pct)

    # Stability band
    if abs_pct <= stable_pct:
        return {
            "severity": "good",
            "title": f"{column} stable ({_fmt_pct(pct)} vs période précédente)",
            "why": f"La somme de {column} est passée de {previous_sum:,.2f} à {current_sum:,.2f}, soit une variation de {_fmt_pct(pct)}, dans la bande de stabilité (±{stable_pct}%).",
            "suggested": "Maintenir le pilotage actuel.",
            "evidence": {
                "columns": [column],
                "metric": "sum",
                "comparison": "vs_previous_report",
                "value": current_sum,
                "previous": previous_sum,
                "delta_pct": pct,
                "unit": "%",
            },
        }

    # Pick severity by magnitude
    if abs_pct >= critical_pct:
        severity: Severity = "critical"
    elif abs_pct >= warn_pct:
        severity = "warning"
    else:
        severity = "info"

    # Flip severity to "good" when the change is favourable given the column semantic.
    if direction == "revenue" and pct > 0:
        severity = "good"
    elif direction == "cost" and pct < 0:
        severity = "good"

    title = f"{column} : {_fmt_pct(pct)} vs période précédente"
    suggested = _suggest(column, direction, pct, severity)

    return {
        "severity": severity,
        "title": title,
        "why": (
            f"Calcul déterministe sur la somme de la colonne « {column} » : "
            f"{previous_sum:,.2f} → {current_sum:,.2f} ({_fmt_pct(pct)}). "
            f"Seuils : info<{warn_pct}%, warning≥{warn_pct}%, critical≥{critical_pct}%."
        ),
        "suggested": suggested,
        "evidence": {
            "columns": [column],
            "metric": "sum",
            "comparison": "vs_previous_report",
            "value": current_sum,
            "previous": previous_sum,
            "delta_pct": pct,
            "unit": "%",
        },
    }


def _suggest(column: str, direction: str, pct: float, severity: Severity) -> str:
    going_up = pct > 0
    if direction == "cost":
        if going_up and severity in ("warning", "critical"):
            return f"Identifier les postes responsables de la hausse de {column} et arbitrer."
        if not going_up:
            return f"Documenter la baisse de {column} pour pérenniser les bonnes pratiques."
    if direction == "revenue":
        if going_up:
            return f"Reproduire les leviers ayant fait progresser {column}."
        if severity in ("warning", "critical"):
            return f"Analyser la baisse de {column} et activer un plan de redressement."
    # neutral
    if severity == "critical":
        return f"Vérifier l'origine de l'écart important sur {column}."
    return f"Surveiller l'évolution de {column} sur la prochaine période."


def _global_action(current: dict[str, Any], previous: dict[str, Any] | None, profile: InsightProfile | None = None) -> dict[str, Any] | None:
    """A headline action: total rows ingested vs previous run."""
    stable_pct = profile.stable_pct if profile else STABLE_PCT
    warn_pct = profile.warn_pct if profile else WARN_PCT
    cur_rows = int(current.get("row_count") or 0)
    if not previous:
        return {
            "severity": "info",
            "title": f"Premier rapport sur ce jeu de données ({cur_rows:,} lignes)",
            "why": "Aucun rapport antérieur n'a été trouvé pour ce jeu de données — pas de comparaison possible.",
            "suggested": "Re-générer un rapport après une nouvelle période pour activer le comparatif automatique.",
            "evidence": {
                "columns": ["__rows__"],
                "metric": "row_count",
                "comparison": "no_previous",
                "value": float(cur_rows),
                "previous": None,
                "delta_pct": None,
                "unit": "rows",
            },
        }
    prev_rows = int(previous.get("row_count") or 0)
    pct = _pct_change(cur_rows, prev_rows)
    if pct is None:
        return None
    return {
        "severity": "info" if abs(pct) <= stable_pct else ("warning" if abs(pct) >= warn_pct else "info"),
        "title": f"Volume de données : {_fmt_pct(pct)} ({prev_rows:,} → {cur_rows:,} lignes)",
        "why": f"Comparaison du nombre de lignes ingérées entre les deux rapports successifs.",
        "suggested": "Vérifier qu'aucune source n'est manquante ou dupliquée." if abs(pct) >= warn_pct else "Volume cohérent.",
        "evidence": {
            "columns": ["__rows__"],
            "metric": "row_count",
            "comparison": "vs_previous_report",
            "value": float(cur_rows),
            "previous": float(prev_rows),
            "delta_pct": pct,
            "unit": "%",
        },
    }


# -- Public API ---------------------------------------------------------------


def compute_deltas(current: dict[str, Any], previous: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    """Return per-numeric-column deltas vs the previous report's metrics."""
    out: dict[str, dict[str, Any]] = {}
    cur_num = (current or {}).get("numeric_summary") or {}
    prev_num = (previous or {}).get("numeric_summary") or {} if previous else {}

    for col, stats in cur_num.items():
        cur_sum = float(stats.get("sum", 0.0))
        prev_stats = prev_num.get(col) if prev_num else None
        prev_sum = float(prev_stats["sum"]) if prev_stats and "sum" in prev_stats else None
        pct = _pct_change(cur_sum, prev_sum) if prev_sum is not None else None
        out[col] = {
            "current": cur_sum,
            "previous": prev_sum,
            "delta_pct": pct,
        }
    return out


def build_actions(current: dict[str, Any], previous: dict[str, Any] | None, profile_key: str | None = None) -> list[dict[str, Any]]:
    """Build the prioritized list of actions for a report.

    `profile_key` selects an InsightProfile that tunes thresholds and column hints.
    """
    profile = get_profile(profile_key)
    actions: list[dict[str, Any]] = []

    # 1) Headline volume action
    head = _global_action(current, previous, profile)
    if head:
        actions.append(head)

    # 2) Per-numeric-column actions
    deltas = compute_deltas(current, previous)
    for col, d in deltas.items():
        action = _build_action_for_column(col, d["current"], d["previous"], d["delta_pct"], profile)
        if action:
            actions.append(action)

    # 3) Sort: critical → warning → good → info; and within group by abs(delta_pct) desc
    rank = {"critical": 0, "warning": 1, "good": 2, "info": 3}

    def _key(a: dict[str, Any]) -> tuple[int, float]:
        ev = a.get("evidence") or {}
        dp = ev.get("delta_pct")
        return (rank.get(a.get("severity", "info"), 9), -abs(dp) if isinstance(dp, (int, float)) else 0.0)

    actions.sort(key=_key)
    return actions
