import logging

from app.celery_app import celery_app
from app.services.data_quality_checks import run_scheduled_data_quality_sync

logger = logging.getLogger(__name__)


@celery_app.task(name="run_data_quality_checks")
def run_data_quality_checks() -> dict:
    n = run_scheduled_data_quality_sync()
    logger.info("data_quality_checks recorded %s new finding rows (approx)", n)
    return {"findings_recorded": n}
