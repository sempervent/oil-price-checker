"""Synchronous persistence path used from Celery workers."""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.redis_client import release_ingest_lock, try_acquire_ingest_lock
from app.observability.metrics import QUARANTINE_EVENTS
from app.db_sync import sync_session_factory
from app.models.enums import BenchmarkCode, FuelGradeCode, IngestionRunStatus
from app.models.geo import State
from app.models.ingestion import IngestionRun, RawSourcePayload
from app.models.pricing import FuelGrade, OilBenchmarkObservation, StateFuelPrice
from app.models.provider import SourceProvider
from app.providers import get_provider_instance
from app.providers.types import ProviderFetchResult

logger = logging.getLogger(__name__)


def _classify_failure(err: str) -> str:
    u = err.lower()
    if any(
        k in u
        for k in (
            "parse",
            "xml",
            "html",
            "json",
            "parsable",
            "elementtree",
            "beautifulsoup",
            "no recognizable",
        )
    ):
        return "parse"
    return "generic"


def run_ingestion_for_provider_code(
    provider_code: str,
    correlation_id: str | None = None,
    trigger_source: str = "celery",
) -> dict:
    settings = get_settings()
    if provider_code == "aaa" and not settings.aaa_ingestion_enabled:
        logger.info("AAA ingestion disabled (AAA_INGESTION_ENABLED=false)")
        return {"provider": provider_code, "new_rows": 0, "skipped": "aaa_disabled"}

    if not try_acquire_ingest_lock(provider_code):
        logger.warning("Skipping ingest for %s: lock held (overlap)", provider_code)
        return {"provider": provider_code, "new_rows": 0, "skipped": "overlap_lock"}

    try:
        return _run_ingestion_locked(
            provider_code, correlation_id=correlation_id, trigger_source=trigger_source
        )
    finally:
        release_ingest_lock(provider_code)


def _run_ingestion_locked(
    provider_code: str,
    *,
    correlation_id: str | None = None,
    trigger_source: str = "celery",
) -> dict:
    session_factory = sync_session_factory()
    now = datetime.now(tz=UTC)

    with session_factory() as session:
        sp = session.scalar(select(SourceProvider).where(SourceProvider.code == provider_code))
        if sp is None:
            raise ValueError(f"Provider not registered in DB: {provider_code}")
        if sp.circuit_open_until and sp.circuit_open_until > now:
            logger.warning("Circuit open for %s until %s", provider_code, sp.circuit_open_until)
            return {"provider": provider_code, "new_rows": 0, "skipped": "circuit_open"}
        if not sp.is_enabled:
            return {"provider": provider_code, "new_rows": 0, "skipped": "provider_disabled"}

    provider = get_provider_instance(provider_code)
    try:
        result: ProviderFetchResult = asyncio.run(provider.fetch())
    except Exception as exc:  # noqa: BLE001
        logger.exception(
            "Provider fetch crashed: %s correlation_id=%s", provider_code, correlation_id
        )
        _record_provider_failure(
            session_factory, provider_code, str(exc), _classify_failure(str(exc))
        )
        return {"provider": provider_code, "new_rows": 0, "error": str(exc)}

    with session_factory() as session:
        sp = session.scalar(select(SourceProvider).where(SourceProvider.code == provider_code))
        if sp is None:
            raise ValueError(f"Provider not registered in DB: {provider_code}")
        run = IngestionRun(
            source_provider_id=sp.id,
            status=IngestionRunStatus.running,
            correlation_id=correlation_id,
            trigger_source=trigger_source,
        )
        session.add(run)
        session.flush()
        session.add(
            RawSourcePayload(
                source_provider_id=sp.id,
                ingestion_run_id=run.id,
                content_type="application/json",
                payload=result.raw_payload,
            )
        )
        session.commit()
        run_id = run.id
        provider_row_id = sp.id

    n = 0
    try:
        with session_factory() as session:
            n += _persist_benchmarks(session, run_id, provider_row_id, result)
            n += _persist_state_fuels(session, run_id, provider_row_id, result)
            run = session.get(IngestionRun, run_id)
            if run:
                run.status = IngestionRunStatus.success
                run.records_ingested = n
                run.completed_at = datetime.now(tz=UTC)
            sp = session.get(SourceProvider, provider_row_id)
            if sp:
                sp.last_successful_fetch_at = datetime.now(tz=UTC)
                sp.last_error = result.parser_notes
                sp.consecutive_failures = 0
                sp.circuit_open_until = None
                sp.schema_drift_failures = 0
            session.commit()
    except Exception as exc:  # noqa: BLE001
        logger.exception(
            "Ingestion failed for %s correlation_id=%s", provider_code, correlation_id
        )
        with session_factory() as session:
            run = session.get(IngestionRun, run_id)
            if run:
                run.status = IngestionRunStatus.failed
                run.error_message = str(exc)
                run.completed_at = datetime.now(tz=UTC)
            _bump_provider_failure(
                session, provider_code, str(exc), _classify_failure(str(exc))
            )
            session.commit()
        return {"provider": provider_code, "new_rows": n, "error": str(exc)}
    try:
        from app.services.data_quality_checks import run_post_ingestion_checks_sync

        run_post_ingestion_checks_sync(provider_code)
    except Exception as dq_exc:  # noqa: BLE001
        logger.warning("post-ingestion data quality checks failed: %s", dq_exc)
    return {"provider": provider_code, "new_rows": n}


def _record_provider_failure(
    session_factory, provider_code: str, err: str, failure_kind: str = "generic"
) -> None:
    with session_factory() as session:
        _bump_provider_failure(session, provider_code, err, failure_kind=failure_kind)
        session.commit()


def _bump_provider_failure(
    session: Session, provider_code: str, err: str, *, failure_kind: str = "generic"
) -> None:
    settings = get_settings()
    sp = session.scalar(select(SourceProvider).where(SourceProvider.code == provider_code))
    if sp is None:
        return
    sp.last_error = err
    sp.consecutive_failures = (sp.consecutive_failures or 0) + 1
    if failure_kind == "parse":
        sp.schema_drift_failures = (sp.schema_drift_failures or 0) + 1
    if sp.schema_drift_failures >= settings.schema_quarantine_threshold:
        sp.is_enabled = False
        sp.auto_disabled_at = datetime.now(tz=UTC)
        sp.auto_disabled_reason = (
            f"Auto-quarantined: {sp.schema_drift_failures} parse/schema drift failures "
            f"(threshold {settings.schema_quarantine_threshold}). Re-enable via Ops after fix."
        )
        logger.error("Provider %s auto-quarantined for schema drift", provider_code)
        QUARANTINE_EVENTS.labels(provider=provider_code).inc()
    if sp.consecutive_failures >= settings.circuit_breaker_failures:
        sp.circuit_open_until = datetime.now(tz=UTC) + timedelta(
            minutes=settings.circuit_breaker_cooldown_minutes
        )
        logger.error(
            "Circuit opened for %s after %s failures until %s",
            provider_code,
            sp.consecutive_failures,
            sp.circuit_open_until,
        )


def _persist_benchmarks(session: Session, run_id: int, provider_id: int, result: ProviderFetchResult) -> int:
    count = 0
    for pt in result.benchmarks:
        stmt = (
            insert(OilBenchmarkObservation)
            .values(
                benchmark_code=pt.benchmark,
                observation_date=pt.observation_date,
                price_usd_per_bbl=pt.price_usd_per_bbl,
                source_provider_id=provider_id,
                published_at=pt.published_at,
                fetched_at=datetime.now(tz=UTC),
                confidence_notes=pt.confidence_notes,
                ingestion_run_id=run_id,
            )
            .on_conflict_do_nothing(constraint="uq_oil_benchmark_observation")
        )
        res = session.execute(stmt)
        if res.rowcount:
            count += int(res.rowcount)
    return count


def _persist_state_fuels(session: Session, run_id: int, provider_id: int, result: ProviderFetchResult) -> int:
    count = 0
    for pt in result.state_fuels:
        state = session.scalar(select(State).where(State.postal_code == pt.state_postal.upper()))
        if state is None:
            continue
        grade = session.scalar(select(FuelGrade).where(FuelGrade.code == pt.grade))
        if grade is None:
            continue
        stmt = (
            insert(StateFuelPrice)
            .values(
                state_id=state.id,
                fuel_grade_id=grade.id,
                price_date=pt.price_date,
                price_per_gallon=pt.price_per_gallon,
                source_provider_id=provider_id,
                published_at=pt.published_at,
                fetched_at=datetime.now(tz=UTC),
                confidence_notes=pt.confidence_notes,
                ingestion_run_id=run_id,
            )
            .on_conflict_do_nothing(constraint="uq_state_fuel_price")
        )
        res = session.execute(stmt)
        if res.rowcount:
            count += int(res.rowcount)
    return count


def seed_demo_prices_if_empty() -> None:
    """Insert minimal synthetic rows when DB has no prices (local dev without API keys)."""
    session_factory = sync_session_factory()
    with session_factory() as session:
        if session.scalar(select(OilBenchmarkObservation).limit(1)) is not None:
            return
        eia = session.scalar(select(SourceProvider).where(SourceProvider.code == "eia"))
        if eia is None:
            return
        today = datetime.now(tz=UTC).date()
        for code, price in [
            (BenchmarkCode.wti, Decimal("78.5000")),
            (BenchmarkCode.brent, Decimal("82.1000")),
            (BenchmarkCode.opec_basket, Decimal("80.2500")),
        ]:
            session.add(
                OilBenchmarkObservation(
                    benchmark_code=code,
                    observation_date=today,
                    price_usd_per_bbl=price,
                    source_provider_id=eia.id,
                    confidence_notes="demo seed (no API key)",
                )
            )
        tn = session.scalar(select(State).where(State.postal_code == "TN"))
        reg = session.scalar(select(FuelGrade).where(FuelGrade.code == FuelGradeCode.regular))
        aaa = session.scalar(select(SourceProvider).where(SourceProvider.code == "aaa"))
        if tn and reg and aaa:
            session.add(
                StateFuelPrice(
                    state_id=tn.id,
                    fuel_grade_id=reg.id,
                    price_date=today,
                    price_per_gallon=Decimal("3.199"),
                    source_provider_id=aaa.id,
                    confidence_notes="demo seed",
                )
            )
        session.commit()
