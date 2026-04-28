"""Celery application + beat schedule entry."""
from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "ayudai",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    timezone="UTC",
    enable_utc=True,
    task_default_queue="default",
)

# Beat: every minute, check schedules due to fire.
celery_app.conf.beat_schedule = {
    "tick-schedules-every-minute": {
        "task": "app.workers.tasks.tick_schedules",
        "schedule": 60.0,
    },
}
