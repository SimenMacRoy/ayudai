"""Business profiles — Phase 2a.

A profile tunes how insights are computed and narrated:
  - thresholds (warning / critical / stable bands)
  - column semantic hints (cost-like vs revenue-like)
  - LLM tone & focus

Profiles are intentionally small and explicit. They give the user
"valeur en 5 minutes" without forcing them to configure anything.

Available profiles
==================
auto        — generic defaults (Phase 1 behaviour)
finance     — costs, revenue, margin, treasury — cost increases are critical
ops         — delays, lead times, throughput, downtime — delay increases are critical
management  — global KPIs, monthly evolution — broader bands, fewer signals
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal


ProfileKey = Literal["auto", "finance", "ops", "management"]


@dataclass(frozen=True)
class InsightProfile:
    key: ProfileKey
    label_en: str
    label_fr: str
    description_en: str
    description_fr: str
    # Threshold percentages on |Δ%|
    stable_pct: float = 2.0
    warn_pct: float = 10.0
    critical_pct: float = 25.0
    # Extra column-name hints — appended to the global hints in insights_service
    cost_hints: tuple[str, ...] = ()
    revenue_hints: tuple[str, ...] = ()
    # AI narrative tone
    tone: str = "factual, concise, neutral"
    focus: str = "general operational reporting"


PROFILES: dict[ProfileKey, InsightProfile] = {
    "auto": InsightProfile(
        key="auto",
        label_en="Auto-detect",
        label_fr="Détection automatique",
        description_en="Generic thresholds. Detects column semantics by name.",
        description_fr="Seuils génériques. Détecte la sémantique des colonnes par leur nom.",
    ),
    "finance": InsightProfile(
        key="finance",
        label_en="Finance",
        label_fr="Finance",
        description_en="Tracks costs, revenue, margins. Cost increases are critical.",
        description_fr="Suit coûts, chiffre d'affaires, marges. Une hausse des coûts est critique.",
        stable_pct=1.5,
        warn_pct=7.0,
        critical_pct=15.0,
        cost_hints=("cogs", "opex", "capex", "achat", "purchase", "supplier", "fournisseur", "tax", "tva", "invoice", "facture", "loss", "perte"),
        revenue_hints=("ebitda", "ebit", "marge_brute", "gross_margin", "net_revenue", "ca_net", "billing", "facturation"),
        tone="precise, quantitative, conservative — like a CFO briefing",
        focus="margin protection, cash-flow risk, cost discipline",
    ),
    "ops": InsightProfile(
        key="ops",
        label_en="Operations",
        label_fr="Opérations",
        description_en="Tracks delays, lead times, throughput. Delay increases are critical.",
        description_fr="Suit délais, temps de cycle, débit. Une hausse des délais est critique.",
        stable_pct=2.0,
        warn_pct=8.0,
        critical_pct=20.0,
        cost_hints=("backlog", "queue", "wait", "attente", "rework", "rebut", "defect", "défaut", "defaut", "incident", "ticket", "sla_breach"),
        revenue_hints=("output", "production", "shipped", "expédié", "expedie", "delivered", "livré", "livre", "completion_rate"),
        tone="action-oriented, time-sensitive — like an ops daily stand-up",
        focus="bottlenecks, SLA risk, throughput trends",
    ),
    "management": InsightProfile(
        key="management",
        label_en="Management",
        label_fr="Direction",
        description_en="Wider bands, focus on monthly evolution and global KPIs.",
        description_fr="Bandes plus larges, focus sur l'évolution mensuelle et les KPIs globaux.",
        stable_pct=3.0,
        warn_pct=12.0,
        critical_pct=30.0,
        cost_hints=(),
        revenue_hints=(),
        tone="strategic, synthetic — like a one-page exec dashboard",
        focus="trend continuity, anomalies that matter at board level",
    ),
}


def get_profile(key: str | None) -> InsightProfile:
    if not key:
        return PROFILES["auto"]
    return PROFILES.get(key, PROFILES["auto"])  # type: ignore[arg-type]


def list_profiles() -> list[dict]:
    return [
        {
            "key": p.key,
            "label_en": p.label_en,
            "label_fr": p.label_fr,
            "description_en": p.description_en,
            "description_fr": p.description_fr,
            "thresholds": {
                "stable_pct": p.stable_pct,
                "warn_pct": p.warn_pct,
                "critical_pct": p.critical_pct,
            },
            "tone": p.tone,
            "focus": p.focus,
        }
        for p in PROFILES.values()
    ]
