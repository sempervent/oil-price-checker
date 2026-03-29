"""Emit alert events with time-window deduplication (reduces duplicate spam)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.alert import AlertEvent
from app.models.enums import AlertEventSeverity
from app.observability.metrics import ALERT_EVENTS_CREATED, ALERT_EVENTS_SUPPRESSED


def try_emit_alert_event_sync(
    session: Session,
    *,
    alert_rule_id: int,
    severity: AlertEventSeverity,
    message: str,
    context: dict | None,
    dedup_key: str | None,
    dedup_window_hours: int = 24,
) -> bool:
    """
    If dedup_key is set, skip when an event with the same rule+key fired within the window.
    Returns True if a new row was queued on the session.
    """
    if dedup_key:
        since = datetime.now(tz=UTC) - timedelta(hours=dedup_window_hours)
        existing = session.scalar(
            select(AlertEvent.id).where(
                AlertEvent.alert_rule_id == alert_rule_id,
                AlertEvent.dedup_key == dedup_key,
                AlertEvent.triggered_at >= since,
            )
        )
        if existing is not None:
            ALERT_EVENTS_SUPPRESSED.labels(reason="dedup_window").inc()
            return False
    session.add(
        AlertEvent(
            alert_rule_id=alert_rule_id,
            severity=severity,
            message=message,
            context=context,
            dedup_key=dedup_key,
        )
    )
    ALERT_EVENTS_CREATED.labels(severity=severity.value).inc()
    return True
