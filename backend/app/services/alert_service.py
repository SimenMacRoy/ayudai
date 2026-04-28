"""Alert evaluation service — Phase 2b.

After a report completes, evaluate every active rule bound to its dataset.
For each rule that fires, send a short, focused e-mail (different from the
full PDF report — alerts are about WHAT to act on, RIGHT NOW).
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.alert_rule import AlertRule
from app.models.report import Report
from app.repositories.repos import AlertRuleRepo
from app.services.email_service import send_alert_email

log = get_logger(__name__)


def _extract_value(metrics: dict[str, Any], column: str, metric: str) -> float | None:
    """Read a single scalar value from a metrics blob."""
    if metric == "row_count":
        v = metrics.get("row_count")
        return float(v) if v is not None else None
    if metric == "delta_pct":
        d = (metrics.get("deltas") or {}).get(column) or {}
        v = d.get("delta_pct")
        return float(v) if v is not None else None
    num = (metrics.get("numeric_summary") or {}).get(column) or {}
    v = num.get(metric)
    return float(v) if v is not None else None


def _matches(value: float, op: str, threshold: float) -> bool:
    if op == "gt":           return value > threshold
    if op == "gte":          return value >= threshold
    if op == "lt":           return value < threshold
    if op == "lte":          return value <= threshold
    if op == "delta_gt":     return value > threshold
    if op == "delta_lt":     return value < threshold
    if op == "delta_abs_gt": return abs(value) > threshold
    return False


def _human_op(op: str) -> str:
    return {
        "gt": ">", "gte": "≥", "lt": "<", "lte": "≤",
        "delta_gt": "Δ% >", "delta_lt": "Δ% <", "delta_abs_gt": "|Δ%| >",
    }.get(op, op)


def evaluate_rules_for_report(db: Session, report: Report) -> list[dict[str, Any]]:
    """Evaluate all active alert rules for `report.dataset_id`. Return the list
    of rules that fired (each as a small dict). Sends emails as side effect.
    """
    fired: list[dict[str, Any]] = []
    metrics = report.metrics_json or {}

    rules: list[AlertRule] = AlertRuleRepo(db).list_active_for_dataset(
        report.dataset_id, report.organization_id
    )
    if not rules:
        return fired

    for rule in rules:
        try:
            value = _extract_value(metrics, rule.column, rule.metric)
            if value is None:
                continue
            if not _matches(value, rule.operator, rule.threshold):
                continue

            # Fire!
            rule.last_triggered_at = datetime.now(timezone.utc)

            payload = {
                "rule_name": rule.name,
                "column": rule.column,
                "metric": rule.metric,
                "operator": rule.operator,
                "operator_human": _human_op(rule.operator),
                "threshold": rule.threshold,
                "value": value,
                "report_id": str(report.id),
                "report_title": report.title,
            }
            fired.append(payload)

            try:
                send_alert_email(
                    recipients=list(rule.recipients),
                    rule_name=rule.name,
                    column=rule.column,
                    metric=rule.metric,
                    operator_human=_human_op(rule.operator),
                    threshold=rule.threshold,
                    value=value,
                    report_title=report.title,
                    report_id=str(report.id),
                )
            except Exception as e:  # noqa: BLE001
                log.warning("alert_email_failed", rule_id=str(rule.id), error=str(e))

        except Exception:  # noqa: BLE001
            log.exception("alert_rule_eval_failed", rule_id=str(rule.id))

    if fired:
        db.commit()
    return fired
