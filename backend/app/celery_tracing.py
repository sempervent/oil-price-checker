"""Propagate correlation context into Celery worker logs (request_id from API)."""

from __future__ import annotations

import logging

from celery import signals

logger = logging.getLogger("celery.correlation")


@signals.task_prerun.connect
def _log_task_correlation(
    sender=None, task_id=None, args=None, kwargs=None, **extra: object
) -> None:
    del kwargs, extra
    a = args or ()
    cid = a[1] if len(a) >= 2 else None
    name = getattr(sender, "name", None) or str(sender)
    logger.info("task_prerun task_id=%s name=%s correlation_id=%s", task_id, name, cid)
