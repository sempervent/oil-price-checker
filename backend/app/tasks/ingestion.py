import logging
import time

from app.celery_app import celery_app
from app.core.config import get_settings
from app.core.redis_client import try_acquire_celery_ingest_dedup
from app.observability.metrics import INGESTION_OUTCOMES, INGESTION_WALL_SECONDS
from app.services.ingestion_sync import run_ingestion_for_provider_code

logger = logging.getLogger(__name__)


@celery_app.task(
    name="ingest_provider",
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=600,
    retry_jitter=True,
    max_retries=5,
    acks_late=True,
)
def ingest_provider(self, provider_code: str, correlation_id: str | None = None) -> dict:
    settings = get_settings()
    if not try_acquire_celery_ingest_dedup(
        provider_code, settings.celery_ingest_dedup_ttl_seconds
    ):
        logger.info(
            "ingest_provider dedup skip provider=%s correlation_id=%s",
            provider_code,
            correlation_id,
        )
        return {"provider": provider_code, "skipped": "dedup"}
    logger.info(
        "ingest_provider start provider=%s correlation_id=%s task_id=%s",
        provider_code,
        correlation_id,
        getattr(getattr(self, "request", None), "id", None),
    )
    t0 = time.monotonic()
    try:
        result = run_ingestion_for_provider_code(
            provider_code, correlation_id=correlation_id, trigger_source="celery"
        )
    finally:
        INGESTION_WALL_SECONDS.labels(provider=provider_code).observe(time.monotonic() - t0)
    if result.get("skipped"):
        INGESTION_OUTCOMES.labels(provider=provider_code, outcome="skipped").inc()
        return result
    if result.get("error"):
        INGESTION_OUTCOMES.labels(provider=provider_code, outcome="error").inc()
        logger.error("ingest_provider error for %s: %s", provider_code, result.get("error"))
        raise RuntimeError(str(result.get("error")))
    INGESTION_OUTCOMES.labels(provider=provider_code, outcome="ok").inc()
    return result
