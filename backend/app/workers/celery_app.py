from celery import Celery
from celery.schedules import crontab

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "signalhunt",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    task_soft_time_limit=180,
    task_time_limit=240,
    task_routes={
        "app.workers.tasks.run_source_collection": {"queue": "collection"},
        "app.workers.tasks.run_all_enabled_sources": {"queue": "collection"},
        "app.workers.tasks.refresh_all_intelligence": {"queue": "intelligence"},
        "app.workers.tasks.cleanup_expired_tokens": {"queue": "cleanup"},
    },
    beat_schedule={
        "scheduled-source-collection": {
            "task": "app.workers.tasks.run_all_enabled_sources",
            "schedule": crontab(minute=0, hour="*/6"),
        },
        "scheduled-token-cleanup": {
            "task": "app.workers.tasks.cleanup_expired_tokens",
            "schedule": crontab(minute=30, hour=3),
        },
    },
)
