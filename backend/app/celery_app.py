import os

from celery import Celery
from celery.schedules import crontab

from app.core.config import get_settings

settings = get_settings()

os.environ.setdefault("CELERY_BROKER_URL", str(settings.celery_broker_url))
os.environ.setdefault("CELERY_RESULT_BACKEND", str(settings.celery_result_backend))

celery_app = Celery(
    "oil_tracker",
    broker=str(settings.celery_broker_url),
    backend=str(settings.celery_result_backend),
    include=[
        "app.tasks.ingestion",
        "app.tasks.alerts",
        "app.tasks.health",
        "app.tasks.data_quality",
    ],
)

import app.celery_tracing  # noqa: E402, F401 — register Celery signals

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)

celery_app.conf.beat_schedule = {
    "ingest-eia": {
        "task": "ingest_provider",
        "schedule": crontab(minute=15, hour="*/6"),
        "args": ("eia", None),
    },
    "ingest-opec": {
        "task": "ingest_provider",
        "schedule": crontab(minute=30, hour=3),
        "args": ("opec", None),
    },
    "ingest-aaa": {
        "task": "ingest_provider",
        "schedule": crontab(minute=45, hour="*/12"),
        "args": ("aaa", None),
    },
    "evaluate-alerts": {
        "task": "evaluate_alert_rules",
        "schedule": crontab(minute=0, hour="*/1"),
    },
    "source-health": {
        "task": "record_source_health",
        "schedule": crontab(minute=10, hour="*/1"),
    },
    "data-quality": {
        "task": "run_data_quality_checks",
        "schedule": crontab(minute=25, hour="*/2"),
    },
}


@celery_app.task(name="ping")
def ping() -> str:
    return "pong"
