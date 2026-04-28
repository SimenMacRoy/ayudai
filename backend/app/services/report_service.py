"""High-level report orchestration (sync entry; worker re-uses this)."""
from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.report import Report, ReportStatus
from app.repositories.repos import DatasetRepo, ReportRepo
from app.services.ai_service import generate_summary
from app.services.alert_service import evaluate_rules_for_report
from app.services.insights_service import build_actions, compute_deltas
from app.services.metrics_service import compute_metrics
from app.services.pdf_service import render_pdf, render_report_html

log = get_logger(__name__)


class ReportService:
    def __init__(self, db: Session):
        self.db = db
        self.reports = ReportRepo(db)
        self.datasets = DatasetRepo(db)

    def create_pending(self, *, organization_id: UUID, dataset_id: UUID, title: str, profile: str = "auto") -> Report:
        ds = self.datasets.get_for_org(dataset_id, organization_id)
        if not ds:
            raise ValueError("dataset_not_found")
        r = Report(
            organization_id=organization_id,
            dataset_id=dataset_id,
            title=title,
            profile=profile or "auto",
            status=ReportStatus.PENDING,
        )
        self.reports.add(r)
        self.db.commit()
        self.db.refresh(r)
        return r

    def run(self, report_id: UUID) -> Report:
        """Execute pipeline for a report. Idempotent-ish: safe to retry on failure."""
        report = self.reports.get(report_id)
        if not report:
            raise ValueError("report_not_found")

        report.status = ReportStatus.RUNNING
        self.db.commit()

        try:
            ds = self.datasets.get_for_org(report.dataset_id, report.organization_id)
            if not ds:
                raise ValueError("dataset_not_found")

            metrics = compute_metrics(ds.storage_path)

            # --- Phase 1: comparative insights ---------------------------------
            previous = self.reports.previous_completed_for_dataset(
                dataset_id=ds.id,
                organization_id=report.organization_id,
                before_report_id=report.id,
            )
            previous_metrics = (previous.metrics_json if previous else None) or None
            actions = build_actions(metrics, previous_metrics, profile_key=report.profile)
            deltas = compute_deltas(metrics, previous_metrics)
            metrics["deltas"] = deltas
            metrics["previous_report_id"] = str(previous.id) if previous else None
            metrics["profile"] = report.profile
            # -------------------------------------------------------------------

            summary = generate_summary(
                metrics, dataset_name=ds.original_filename, actions=actions
            )
            summary["actions"] = actions  # surfaced to UI + PDF

            html = render_report_html(
                title=report.title,
                dataset_name=ds.original_filename,
                metrics=metrics,
                summary=summary,
            )
            pdf_path = render_pdf(
                organization_id=report.organization_id,
                report_id=report.id,
                html=html,
            )

            report.metrics_json = metrics
            report.ai_summary_json = summary
            report.pdf_path = pdf_path
            report.status = ReportStatus.COMPLETED
            report.error_message = None
            self.db.commit()
            self.db.refresh(report)

            # --- Phase 2b: evaluate alert rules and email recipients ---------
            try:
                fired = evaluate_rules_for_report(self.db, report)
                if fired:
                    # Persist fired alerts inside ai_summary_json so the UI can show them
                    summary["triggered_alerts"] = fired
                    report.ai_summary_json = summary
                    self.db.commit()
                    self.db.refresh(report)
                    log.info("alerts_fired", report_id=str(report.id), count=len(fired))
            except Exception:  # noqa: BLE001
                log.exception("alert_evaluation_failed", report_id=str(report.id))
            # -----------------------------------------------------------------
            log.info("report_completed", report_id=str(report.id))
            return report
        except Exception as e:  # noqa: BLE001
            log.exception("report_failed", report_id=str(report.id))
            report.status = ReportStatus.FAILED
            report.error_message = f"{e.__class__.__name__}: {e}"[:1000]
            self.db.commit()
            raise
