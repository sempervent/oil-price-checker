"""Celery tasks for alert rule evaluation."""

import logging
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from statistics import mean, pstdev

from sqlalchemy import and_, func, select

from app.celery_app import celery_app
from app.db_sync import sync_session_factory
from app.models.alert import AlertRule
from app.models.enums import AlertEventSeverity, AlertRuleType, FuelGradeCode
from app.models.pricing import StateFuelPrice
from app.models.provider import SourceProvider
from app.services.alert_emit import try_emit_alert_event_sync

logger = logging.getLogger(__name__)


@celery_app.task(name="evaluate_alert_rules")
def evaluate_alert_rules() -> dict:
    session_factory = sync_session_factory()
    triggered = 0
    with session_factory() as session:
        rules = session.scalars(select(AlertRule).where(AlertRule.is_enabled.is_(True))).all()
        for rule in rules:
            try:
                triggered += _evaluate_rule(session, rule)
            except Exception as exc:  # noqa: BLE001
                logger.exception("Rule evaluation failed: %s", rule.id)
                if try_emit_alert_event_sync(
                    session,
                    alert_rule_id=rule.id,
                    severity=AlertEventSeverity.critical,
                    message=f"Evaluator error: {exc}",
                    context={"rule_id": rule.id},
                    dedup_key=f"eval_err:{rule.id}",
                    dedup_window_hours=1,
                ):
                    triggered += 1
        session.commit()
    return {"triggered": triggered}


def _evaluate_rule(session, rule: AlertRule) -> int:
    count = 0
    cfg = rule.config or {}
    if rule.rule_type == AlertRuleType.threshold_state_price:
        count += _threshold_state(session, rule, cfg)
    elif rule.rule_type == AlertRuleType.pct_change_dod:
        count += _pct_change_dod(session, rule, cfg)
    elif rule.rule_type == AlertRuleType.source_stale:
        count += _source_stale(session, rule, cfg)
    elif rule.rule_type == AlertRuleType.benchmark_spike:
        count += _benchmark_spike(session, rule, cfg)
    elif rule.rule_type == AlertRuleType.anomaly_zscore:
        count += _anomaly_zscore(session, rule, cfg)
    elif rule.rule_type == AlertRuleType.cross_source_divergence:
        count += _cross_source(session, rule, cfg)
    elif rule.rule_type == AlertRuleType.scheduled_comparison:
        count += _scheduled_comparison(session, rule, cfg)
    return count


def _threshold_state(session, rule: AlertRule, cfg: dict) -> int:
    postal = str(cfg.get("state_postal", "")).upper()
    max_price = Decimal(str(cfg.get("max_price_per_gallon", "999")))
    grade = FuelGradeCode(str(cfg.get("grade", "REGULAR")))
    if not postal:
        return 0
    from app.models.geo import State
    from app.models.pricing import FuelGrade

    st = session.scalar(select(State).where(State.postal_code == postal))
    g = session.scalar(select(FuelGrade).where(FuelGrade.code == grade))
    if st is None or g is None:
        return 0
    row = session.scalar(
        select(StateFuelPrice)
        .where(
            StateFuelPrice.state_id == st.id,
            StateFuelPrice.fuel_grade_id == g.id,
        )
        .order_by(StateFuelPrice.price_date.desc())
        .limit(1)
    )
    if row is None or row.price_per_gallon <= max_price:
        return 0
    dk = f"thresh:{rule.id}:{postal}:{grade.value}"
    return int(
        try_emit_alert_event_sync(
            session,
            alert_rule_id=rule.id,
            severity=AlertEventSeverity.warning,
            message=f"{postal} {grade.value} {row.price_per_gallon} exceeds {max_price}",
            context={"state": postal, "price": str(row.price_per_gallon), "threshold": str(max_price)},
            dedup_key=dk,
        )
    )


def _pct_change_dod(session, rule: AlertRule, cfg: dict) -> int:
    threshold_pct = float(cfg.get("threshold_pct", 10))
    grade = FuelGradeCode(str(cfg.get("grade", "REGULAR")))
    from app.models.geo import State
    from app.models.pricing import FuelGrade

    g = session.scalar(select(FuelGrade).where(FuelGrade.code == grade))
    if g is None:
        return 0
    today = datetime.now(tz=UTC).date()
    yesterday = today - timedelta(days=1)
    states = session.scalars(select(State)).all()
    triggered = 0
    for st in states:
        p_today = session.scalar(
            select(StateFuelPrice.price_per_gallon)
            .where(
                StateFuelPrice.state_id == st.id,
                StateFuelPrice.fuel_grade_id == g.id,
                StateFuelPrice.price_date == today,
            )
            .limit(1)
        )
        p_y = session.scalar(
            select(StateFuelPrice.price_per_gallon)
            .where(
                StateFuelPrice.state_id == st.id,
                StateFuelPrice.fuel_grade_id == g.id,
                StateFuelPrice.price_date == yesterday,
            )
            .limit(1)
        )
        if p_today is None or p_y is None or p_y == 0:
            continue
        change = abs(float(p_today - p_y) / float(p_y) * 100.0)
        if change >= threshold_pct:
            dk = f"pct:{rule.id}:{st.postal_code}:{grade.value}:{today.isoformat()}"
            if try_emit_alert_event_sync(
                session,
                alert_rule_id=rule.id,
                severity=AlertEventSeverity.warning,
                message=f"{st.postal_code} {grade.value} DoD change {change:.2f}%",
                context={
                    "state": st.postal_code,
                    "pct": change,
                    "threshold_pct": threshold_pct,
                    "today": str(today),
                },
                dedup_key=dk,
            ):
                triggered += 1
    return triggered


def _source_stale(session, rule: AlertRule, cfg: dict) -> int:
    code = str(cfg.get("provider_code", ""))
    p = session.scalar(select(SourceProvider).where(SourceProvider.code == code))
    if p is None or p.last_successful_fetch_at is None:
        dk = f"stale_nofetch:{rule.id}:{code}"
        return int(
            try_emit_alert_event_sync(
                session,
                alert_rule_id=rule.id,
                severity=AlertEventSeverity.critical,
                message=f"Provider {code} has no successful fetch",
                context={"provider": code},
                dedup_key=dk,
            )
        )
    hours = float(cfg.get("max_age_hours", p.expected_freshness_hours))
    age = datetime.now(tz=UTC) - p.last_successful_fetch_at
    if age > timedelta(hours=hours):
        day = datetime.now(tz=UTC).date().isoformat()
        dk = f"stale_age:{rule.id}:{code}:{day}"
        return int(
            try_emit_alert_event_sync(
                session,
                alert_rule_id=rule.id,
                severity=AlertEventSeverity.warning,
                message=f"Provider {code} stale ({age.total_seconds()/3600:.1f}h)",
                context={"provider": code, "max_age_hours": hours},
                dedup_key=dk,
            )
        )
    return 0


def _benchmark_spike(session, rule: AlertRule, cfg: dict) -> int:
    from app.models.enums import BenchmarkCode
    from app.models.pricing import OilBenchmarkObservation

    code = BenchmarkCode(str(cfg.get("benchmark", "WTI")))
    threshold_pct = float(cfg.get("threshold_pct", 5))
    today = datetime.now(tz=UTC).date()
    y = today - timedelta(days=1)
    p_t = session.scalar(
        select(OilBenchmarkObservation.price_usd_per_bbl)
        .where(
            OilBenchmarkObservation.benchmark_code == code,
            OilBenchmarkObservation.observation_date == today,
        )
        .limit(1)
    )
    p_y = session.scalar(
        select(OilBenchmarkObservation.price_usd_per_bbl)
        .where(
            OilBenchmarkObservation.benchmark_code == code,
            OilBenchmarkObservation.observation_date == y,
        )
        .limit(1)
    )
    if p_t is None or p_y is None or p_y == 0:
        return 0
    change = abs(float(p_t - p_y) / float(p_y) * 100.0)
    if change >= threshold_pct:
        dk = f"bench_spike:{rule.id}:{code.value}:{today.isoformat()}"
        return int(
            try_emit_alert_event_sync(
                session,
                alert_rule_id=rule.id,
                severity=AlertEventSeverity.warning,
                message=f"{code.value} moved {change:.2f}% DoD",
                context={"benchmark": code.value, "pct": change, "threshold_pct": threshold_pct},
                dedup_key=dk,
            )
        )
    return 0


def _anomaly_zscore(session, rule: AlertRule, cfg: dict) -> int:
    postal = str(cfg.get("state_postal", "")).upper()
    window = int(cfg.get("window_days", 30))
    z_threshold = float(cfg.get("z_threshold", 3.0))
    from app.models.geo import State
    from app.models.pricing import FuelGrade

    st = session.scalar(select(State).where(State.postal_code == postal))
    g = session.scalar(select(FuelGrade).where(FuelGrade.code == FuelGradeCode.regular))
    if st is None or g is None:
        return 0
    end = datetime.now(tz=UTC).date()
    start = end - timedelta(days=window)
    prices = session.scalars(
        select(StateFuelPrice.price_per_gallon)
        .where(
            and_(
                StateFuelPrice.state_id == st.id,
                StateFuelPrice.fuel_grade_id == g.id,
                StateFuelPrice.price_date >= start,
                StateFuelPrice.price_date <= end,
            )
        )
        .order_by(StateFuelPrice.price_date.asc())
    ).all()
    vals = [float(p) for p in prices]
    if len(vals) < 5:
        return 0
    mu = mean(vals[:-1])
    sigma = pstdev(vals[:-1]) or 1e-9
    last = vals[-1]
    z = abs(last - mu) / sigma
    if z >= z_threshold:
        dk = f"zscore:{rule.id}:{postal}:{end.isoformat()}"
        return int(
            try_emit_alert_event_sync(
                session,
                alert_rule_id=rule.id,
                severity=AlertEventSeverity.info,
                message=f"{postal} regular z-score {z:.2f}",
                context={"state": postal, "z": z, "z_threshold": z_threshold},
                dedup_key=dk,
            )
        )
    return 0


def _cross_source(session, rule: AlertRule, cfg: dict) -> int:
    postal = str(cfg.get("state_postal", "")).upper()
    max_diff = Decimal(str(cfg.get("max_diff_per_gallon", "0.25")))
    from app.models.geo import State
    from app.models.pricing import FuelGrade

    st = session.scalar(select(State).where(State.postal_code == postal))
    g = session.scalar(select(FuelGrade).where(FuelGrade.code == FuelGradeCode.regular))
    eia = session.scalar(select(SourceProvider).where(SourceProvider.code == "eia"))
    aaa = session.scalar(select(SourceProvider).where(SourceProvider.code == "aaa"))
    if st is None or g is None or eia is None or aaa is None:
        return 0
    d = session.scalar(select(func.max(StateFuelPrice.price_date)).where(StateFuelPrice.state_id == st.id))
    if d is None:
        return 0
    p_eia = session.scalar(
        select(StateFuelPrice.price_per_gallon).where(
            StateFuelPrice.state_id == st.id,
            StateFuelPrice.fuel_grade_id == g.id,
            StateFuelPrice.price_date == d,
            StateFuelPrice.source_provider_id == eia.id,
        )
    )
    p_aaa = session.scalar(
        select(StateFuelPrice.price_per_gallon).where(
            StateFuelPrice.state_id == st.id,
            StateFuelPrice.fuel_grade_id == g.id,
            StateFuelPrice.price_date == d,
            StateFuelPrice.source_provider_id == aaa.id,
        )
    )
    if p_eia is None or p_aaa is None:
        return 0
    if abs(p_eia - p_aaa) > max_diff:
        dk = f"cross:{rule.id}:{postal}:{d.isoformat()}"
        return int(
            try_emit_alert_event_sync(
                session,
                alert_rule_id=rule.id,
                severity=AlertEventSeverity.warning,
                message=f"{postal} EIA vs AAA diff {abs(p_eia - p_aaa)} on {d}",
                context={"eia": str(p_eia), "aaa": str(p_aaa), "max_diff": str(max_diff), "date": str(d)},
                dedup_key=dk,
            )
        )
    return 0


def _scheduled_comparison(session, rule: AlertRule, cfg: dict) -> int:
    message = str(cfg.get("message", "Scheduled comparison executed"))
    day = datetime.now(tz=UTC).date().isoformat()
    dk = f"sched:{rule.id}:{day}"
    return int(
        try_emit_alert_event_sync(
            session,
            alert_rule_id=rule.id,
            severity=AlertEventSeverity.info,
            message=message,
            context={"rule": rule.name},
            dedup_key=dk,
        )
    )
