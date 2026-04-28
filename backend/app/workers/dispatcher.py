"""Dispatcher abstraction so the API layer doesn't hard-depend on Celery.

In dev (no Redis), tasks run inline in a background thread.
In prod, they go through Celery.
"""
from __future__ import annotations

import threading
from uuid import UUID

from app.core.config import settings
from app.core.logging import get_logger

log = get_logger(__name__)


def _has_celery() -> bool:
    # Heuristic: production uses redis://. In dev we set CELERY_BROKER_URL to "memory://" or empty.
    return bool(settings.CELERY_BROKER_URL) and settings.CELERY_BROKER_URL.startswith("redis")


def dispatch_generate_report(report_id: UUID) -> None:
    if _has_celery():
        from app.workers.tasks import generate_report_task
        generate_report_task.delay(str(report_id))
        return

    # Sync fallback: run in background thread so HTTP request returns fast.
    def _run() -> None:
        from app.db.session import SessionLocal
        from app.services.report_service import ReportService
        db = SessionLocal()
        try:
            ReportService(db).run(report_id)
        except Exception:  # noqa: BLE001
            log.exception("inline_report_failed", report_id=str(report_id))
        finally:
            db.close()

    threading.Thread(target=_run, daemon=True).start()
