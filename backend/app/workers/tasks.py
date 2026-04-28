"""Celery tasks: report generation + scheduled-report tick."""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from croniter import croniter

from app.core.logging import configure_logging, get_logger
from app.db.session import SessionLocal
from app.models.report import ReportStatus
from app.repositories.repos import DatasetRepo, ScheduleRepo
from app.services.email_service import send_report_email
from app.services.report_service import ReportService
from app.workers.celery_app import celery_app

configure_logging()
log = get_logger(__name__)


@celery_app.task(name="app.workers.tasks.generate_report_task", bind=True, max_retries=2)
def generate_report_task(self, report_id: str) -> str:
    db = SessionLocal()
    try:
        ReportService(db).run(UUID(report_id))
        return report_id
    except Exception as e:  # noqa: BLE001
        log.error("report_task_failed", report_id=report_id, error=str(e))
        raise self.retry(exc=e, countdown=30)
    finally:
        db.close()


@celery_app.task(name="app.workers.tasks.deliver_scheduled_report")
def deliver_scheduled_report(schedule_id: str) -> None:
    db = SessionLocal()
    try:
        s = db.get(__import__("app.models.schedule", fromlist=["Schedule"]).Schedule, UUID(schedule_id))
        if not s or not s.active:
            return

        ds = DatasetRepo(db).get_for_org(s.dataset_id, s.organization_id)
        if not ds:
            log.warning("schedule_dataset_missing", schedule_id=schedule_id)
            return

        report = ReportService(db).create_pending(
            organization_id=s.organization_id,
            dataset_id=s.dataset_id,
            title=f"{s.name} — {datetime.utcnow().strftime('%Y-%m-%d %H:%M')}",
        )
        ReportService(db).run(report.id)
        db.refresh(report)

        if report.status == ReportStatus.COMPLETED:
            send_report_email(
                recipients=list(s.recipients),
                subject=f"[AyudAI] {report.title}",
                body=(
                    f"Hello,\n\nYour scheduled report '{s.name}' is attached.\n\n"
                    f"Headline: {report.ai_summary_json.get('headline','')}\n\n"
                    "— AyudAI"
                ),
                pdf_path=report.pdf_path,
            )

        s.last_run_at = datetime.now(timezone.utc)
        s.next_run_at = croniter(s.cron, s.last_run_at).get_next(datetime)
        db.commit()
    finally:
        db.close()


@celery_app.task(name="app.workers.tasks.tick_schedules")
def tick_schedules() -> int:
    """Every minute: enqueue any schedules whose next_run_at has passed."""
    db = SessionLocal()
    fired = 0
    try:
        now = datetime.now(timezone.utc)
        for s in ScheduleRepo(db).list_active():
            if s.next_run_at is None:
                # First-time bootstrap: compute from now
                s.next_run_at = croniter(s.cron, now).get_next(datetime)
                db.commit()
                continue
            if s.next_run_at <= now:
                deliver_scheduled_report.delay(str(s.id))
                # Tentatively advance to avoid double-fire if tick is slow
                s.next_run_at = croniter(s.cron, now).get_next(datetime)
                db.commit()
                fired += 1
        return fired
    finally:
        db.close()
