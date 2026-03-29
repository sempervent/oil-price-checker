"""Sanity checks and cross-source comparisons on ingested prices (non-destructive flags)."""

from __future__ import annotations

import hashlib
import logging
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db_sync import sync_session_factory
from app.models.data_quality import DataQualityFinding
from app.models.enums import FuelGradeCode
from app.models.geo import State
from app.models.pricing import FuelGrade, OilBenchmarkObservation, StateFuelPrice
from app.models.provider import SourceProvider
from app.observability.metrics import DATA_QUALITY_FINDINGS

logger = logging.getLogger(__name__)


def _fingerprint(parts: tuple[str, ...]) -> str:
    raw = "|".join(parts)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def _recent_open_fingerprint_exists(session: Session, fp: str, hours: int = 48) -> bool:
    since = datetime.now(tz=UTC) - timedelta(hours=hours)
    row = session.scalar(
        select(DataQualityFinding.id).where(
            DataQualityFinding.dedup_fingerprint == fp,
            DataQualityFinding.cleared_at.is_(None),
            DataQualityFinding.created_at >= since,
        )
    )
    return row is not None


def _record_finding(
    session: Session,
    *,
    finding_type: str,
    severity: str,
    summary: str,
    detail: str | None,
    context: dict | None,
    fingerprint: str,
    provider_id: int | None,
) -> None:
    if _recent_open_fingerprint_exists(session, fingerprint):
        return
    session.add(
        DataQualityFinding(
            finding_type=finding_type,
            severity=severity,
            summary=summary,
            detail=detail,
            context=context,
            dedup_fingerprint=fingerprint,
            source_provider_id=provider_id,
        )
    )
    DATA_QUALITY_FINDINGS.labels(finding_type=finding_type, severity=severity).inc()


def run_post_ingestion_checks_sync(provider_code: str) -> int:
    """Run checks biased toward the provider that just ingested."""
    settings = get_settings()
    factory = sync_session_factory()
    n = 0
    with factory() as session:
        sp = session.scalar(select(SourceProvider).where(SourceProvider.code == provider_code))
        sp_id = sp.id if sp else None
        n += _check_negative_gas(session, sp_id)
        n += _check_absurd_gas(session, settings, sp_id)
        n += _check_negative_benchmarks(session, sp_id)
        n += _check_absurd_benchmarks(session, sp_id)
        n += _check_cross_source_regular(session, settings)
        n += _check_rolling_gas_spikes(session, settings)
        session.commit()
    return n


def run_scheduled_data_quality_sync() -> int:
    """Full pass (hourly beat) without provider bias."""
    factory = sync_session_factory()
    settings = get_settings()
    n = 0
    with factory() as session:
        n += _check_negative_gas(session, None)
        n += _check_absurd_gas(session, settings, None)
        n += _check_negative_benchmarks(session, None)
        n += _check_absurd_benchmarks(session, None)
        n += _check_cross_source_regular(session, settings)
        n += _check_rolling_gas_spikes(session, settings)
        session.commit()
    return n


def _check_negative_gas(session: Session, source_provider_id: int | None) -> int:
    q = select(StateFuelPrice).where(StateFuelPrice.price_per_gallon < 0).limit(50)
    if source_provider_id is not None:
        q = q.where(StateFuelPrice.source_provider_id == source_provider_id)
    rows = list(session.scalars(q).all())
    c = 0
    for row in rows:
        fp = _fingerprint(("neg_gas", str(row.id)))
        _record_finding(
            session,
            finding_type="negative_gas_price",
            severity="critical",
            summary=f"Negative gas price row id={row.id}",
            detail=str(row.price_per_gallon),
            context={"row_id": row.id, "state_id": row.state_id},
            fingerprint=fp,
            provider_id=row.source_provider_id,
        )
        c += 1
    return c


def _check_absurd_gas(session: Session, settings, source_provider_id: int | None) -> int:
    max_p = Decimal(str(settings.data_quality_max_gas_price_per_gallon))
    q = select(StateFuelPrice).where(StateFuelPrice.price_per_gallon > max_p).limit(50)
    if source_provider_id is not None:
        q = q.where(StateFuelPrice.source_provider_id == source_provider_id)
    rows = list(session.scalars(q).all())
    c = 0
    for row in rows:
        fp = _fingerprint(("absurd_gas", str(row.id)))
        _record_finding(
            session,
            finding_type="absurd_gas_price",
            severity="warning",
            summary=f"Gas price above sanity cap ({max_p})",
            detail=str(row.price_per_gallon),
            context={"row_id": row.id, "cap": str(max_p)},
            fingerprint=fp,
            provider_id=row.source_provider_id,
        )
        c += 1
    return c


def _check_negative_benchmarks(session: Session, source_provider_id: int | None) -> int:
    q = select(OilBenchmarkObservation).where(OilBenchmarkObservation.price_usd_per_bbl < 0).limit(50)
    if source_provider_id is not None:
        q = q.where(OilBenchmarkObservation.source_provider_id == source_provider_id)
    rows = list(session.scalars(q).all())
    c = 0
    for row in rows:
        fp = _fingerprint(("neg_bench", str(row.id)))
        _record_finding(
            session,
            finding_type="negative_benchmark",
            severity="critical",
            summary=f"Negative benchmark row id={row.id}",
            detail=str(row.price_usd_per_bbl),
            context={"row_id": row.id, "benchmark": row.benchmark_code.value},
            fingerprint=fp,
            provider_id=row.source_provider_id,
        )
        c += 1
    return c


def _check_absurd_benchmarks(session: Session, source_provider_id: int | None) -> int:
    q = select(OilBenchmarkObservation).where(OilBenchmarkObservation.price_usd_per_bbl > 500).limit(50)
    if source_provider_id is not None:
        q = q.where(OilBenchmarkObservation.source_provider_id == source_provider_id)
    rows = list(session.scalars(q).all())
    c = 0
    for row in rows:
        fp = _fingerprint(("absurd_bench", str(row.id)))
        _record_finding(
            session,
            finding_type="absurd_benchmark",
            severity="warning",
            summary="Benchmark price above sanity cap (500 USD/bbl)",
            detail=str(row.price_usd_per_bbl),
            context={"row_id": row.id},
            fingerprint=fp,
            provider_id=row.source_provider_id,
        )
        c += 1
    return c


def _check_cross_source_regular(session: Session, settings) -> int:
    eia = session.scalar(select(SourceProvider).where(SourceProvider.code == "eia"))
    aaa = session.scalar(select(SourceProvider).where(SourceProvider.code == "aaa"))
    reg = session.scalar(select(FuelGrade).where(FuelGrade.code == FuelGradeCode.regular))
    if eia is None or aaa is None or reg is None:
        return 0
    tol = Decimal(str(settings.data_quality_cross_source_max_diff_per_gallon))
    states = session.scalars(select(State)).all()
    c = 0
    for st in states:
        d = session.scalar(
            select(func.max(StateFuelPrice.price_date)).where(StateFuelPrice.state_id == st.id)
        )
        if d is None:
            continue
        p_eia = session.scalar(
            select(StateFuelPrice.price_per_gallon).where(
                StateFuelPrice.state_id == st.id,
                StateFuelPrice.fuel_grade_id == reg.id,
                StateFuelPrice.price_date == d,
                StateFuelPrice.source_provider_id == eia.id,
            )
        )
        p_aaa = session.scalar(
            select(StateFuelPrice.price_per_gallon).where(
                StateFuelPrice.state_id == st.id,
                StateFuelPrice.fuel_grade_id == reg.id,
                StateFuelPrice.price_date == d,
                StateFuelPrice.source_provider_id == aaa.id,
            )
        )
        if p_eia is None or p_aaa is None:
            continue
        diff = abs(p_eia - p_aaa)
        if diff <= tol:
            continue
        fp = _fingerprint(("cross", st.postal_code, str(d), str(p_eia), str(p_aaa)))
        if _recent_open_fingerprint_exists(session, fp, hours=6):
            continue
        _record_finding(
            session,
            finding_type="cross_source_divergence",
            severity="warning",
            summary=f"{st.postal_code} EIA vs AAA regular diverge by {diff} on {d}",
            detail=f"EIA={p_eia} AAA={p_aaa} tolerance={tol}",
            context={
                "state": st.postal_code,
                "date": str(d),
                "eia": str(p_eia),
                "aaa": str(p_aaa),
                "tolerance": str(tol),
            },
            fingerprint=fp,
            provider_id=None,
        )
        c += 1
    return min(c, 200)


def _check_rolling_gas_spikes(session: Session, settings) -> int:
    """Flag large % moves between the two latest observations per state/grade."""
    threshold_pct = float(settings.data_quality_gas_spike_pct)
    max_hours = settings.data_quality_gas_spike_max_hours_apart
    grades = session.scalars(select(FuelGrade)).all()
    states = session.scalars(select(State)).all()
    c = 0
    for st in states:
        for g in grades:
            rows = list(
                session.scalars(
                    select(StateFuelPrice)
                    .where(
                        StateFuelPrice.state_id == st.id,
                        StateFuelPrice.fuel_grade_id == g.id,
                    )
                    .order_by(StateFuelPrice.price_date.desc())
                    .limit(2)
                ).all()
            )
            if len(rows) < 2:
                continue
            newer, older = rows[0], rows[1]
            if older.price_per_gallon == 0:
                continue
            pct = abs(
                float((newer.price_per_gallon - older.price_per_gallon) / older.price_per_gallon * 100)
            )
            if pct < threshold_pct:
                continue
            delta_h = (newer.price_date - older.price_date).days * 24
            if delta_h > max_hours:
                continue
            fp = _fingerprint(
                ("spike", str(st.id), str(g.id), str(newer.price_date), str(newer.price_per_gallon))
            )
            if _recent_open_fingerprint_exists(session, fp, hours=24):
                continue
            _record_finding(
                session,
                finding_type="gas_price_spike",
                severity="warning",
                summary=f"{st.postal_code} {g.code.value} jumped {pct:.1f}% vs prior row",
                detail=f"{older.price_per_gallon} -> {newer.price_per_gallon}",
                context={
                    "state": st.postal_code,
                    "grade": g.code.value,
                    "pct": pct,
                    "older_date": str(older.price_date),
                    "newer_date": str(newer.price_date),
                },
                fingerprint=fp,
                provider_id=newer.source_provider_id,
            )
            c += 1
    return min(c, 100)
