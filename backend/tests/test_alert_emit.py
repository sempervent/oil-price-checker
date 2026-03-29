"""Unit tests for alert event deduplication (no DB)."""

from unittest.mock import MagicMock

from app.models.enums import AlertEventSeverity
from app.services.alert_emit import try_emit_alert_event_sync


def test_emit_without_dedup_skips_lookup_and_adds() -> None:
    session = MagicMock()
    session.scalar.return_value = None
    ok = try_emit_alert_event_sync(
        session,
        alert_rule_id=7,
        severity=AlertEventSeverity.warning,
        message="m",
        context=None,
        dedup_key=None,
    )
    assert ok is True
    session.scalar.assert_not_called()
    session.add.assert_called_once()


def test_emit_with_dedup_adds_when_no_prior() -> None:
    session = MagicMock()
    session.scalar.return_value = None
    ok = try_emit_alert_event_sync(
        session,
        alert_rule_id=7,
        severity=AlertEventSeverity.warning,
        message="m",
        context=None,
        dedup_key="same-key",
    )
    assert ok is True
    session.scalar.assert_called_once()
    session.add.assert_called_once()


def test_emit_with_dedup_suppresses_when_prior_in_window() -> None:
    session = MagicMock()
    session.scalar.return_value = 99
    ok = try_emit_alert_event_sync(
        session,
        alert_rule_id=7,
        severity=AlertEventSeverity.warning,
        message="m",
        context=None,
        dedup_key="same-key",
    )
    assert ok is False
    session.add.assert_not_called()
