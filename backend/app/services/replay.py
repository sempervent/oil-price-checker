"""Replay stored raw payloads through current parsers (forensics, drift diagnosis)."""

from __future__ import annotations

from dataclasses import asdict
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models.enums import IngestionRunStatus
from app.models.ingestion import IngestionRun, RawSourcePayload
from app.models.pricing import OilBenchmarkObservation, StateFuelPrice
from app.models.provider import SourceProvider
from app.providers.types import ProviderFetchResult


def _json_safe(obj: Any) -> Any:
    if isinstance(obj, Enum):
        return obj.value
    if isinstance(obj, date) and not isinstance(obj, datetime):
        return obj.isoformat()
    if isinstance(obj, datetime):
        return obj.isoformat()
    if isinstance(obj, Decimal):
        return str(obj)
    if isinstance(obj, dict):
        return {k: _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_json_safe(x) for x in obj]
    return obj


def parse_dispatch(provider_code: str, raw: dict[str, Any]) -> ProviderFetchResult:
    code = provider_code.lower()
    if code == "eia":
        from app.providers.eia import parse_stored_payload

        return parse_stored_payload(raw)
    if code == "opec":
        from app.providers.opec import parse_stored_payload

        return parse_stored_payload(raw)
    if code == "aaa":
        from app.providers.aaa import parse_stored_payload

        return parse_stored_payload(raw)
    msg = f"Unknown provider for replay: {provider_code}"
    raise ValueError(msg)


def list_raw_payloads(
    session: Session,
    *,
    provider_code: str | None = None,
    limit: int = 50,
    run_status: str | None = None,
) -> list[dict[str, Any]]:
    stmt = (
        select(RawSourcePayload, SourceProvider, IngestionRun)
        .join(SourceProvider, RawSourcePayload.source_provider_id == SourceProvider.id)
        .outerjoin(IngestionRun, RawSourcePayload.ingestion_run_id == IngestionRun.id)
        .order_by(desc(RawSourcePayload.fetched_at))
        .limit(limit)
    )
    if provider_code:
        stmt = stmt.where(SourceProvider.code == provider_code)
    if run_status:
        stmt = stmt.where(IngestionRun.status == IngestionRunStatus(run_status))
    rows = session.execute(stmt).all()
    out: list[dict[str, Any]] = []
    for payload, prov, run in rows:
        out.append(
            {
                "id": payload.id,
                "provider_code": prov.code,
                "ingestion_run_id": payload.ingestion_run_id,
                "run_status": run.status.value if run else None,
                "fetched_at": payload.fetched_at.isoformat(),
                "content_type": payload.content_type,
            }
        )
    return out


def replay_payload_report(
    session: Session,
    payload_id: int,
    *,
    dry_run: bool = True,
    apply_writes: bool = False,
) -> dict[str, Any]:
    """Re-parse payload and compare counts to normalized rows for the same run (if any)."""
    row = session.get(RawSourcePayload, payload_id)
    if row is None:
        msg = f"Raw payload {payload_id} not found"
        raise ValueError(msg)
    prov = session.get(SourceProvider, row.source_provider_id)
    if prov is None:
        raise ValueError("Source provider missing")
    parsed = parse_dispatch(prov.code, row.payload)
    report: dict[str, Any] = {
        "payload_id": payload_id,
        "provider_code": prov.code,
        "parser_version_db": prov.parser_version,
        "dry_run": dry_run,
        "apply_writes": apply_writes,
        "parsed": {
            "benchmark_count": len(parsed.benchmarks),
            "state_fuel_count": len(parsed.state_fuels),
            "parser_notes": parsed.parser_notes,
            "benchmarks_sample": [_json_safe(asdict(b)) for b in parsed.benchmarks[:50]],
            "state_fuels_sample": [_json_safe(asdict(sf)) for sf in parsed.state_fuels[:50]],
        },
    }
    if row.ingestion_run_id:
        run_id = row.ingestion_run_id
        bm_db = list(
            session.scalars(
                select(OilBenchmarkObservation).where(
                    OilBenchmarkObservation.ingestion_run_id == run_id
                )
            ).all()
        )
        sf_db = list(
            session.scalars(
                select(StateFuelPrice).where(StateFuelPrice.ingestion_run_id == run_id)
            ).all()
        )
        report["stored_normalized_counts"] = {
            "benchmarks": len(bm_db),
            "state_fuels": len(sf_db),
        }
        report["diff"] = {
            "benchmark_delta": len(parsed.benchmarks) - len(bm_db),
            "state_fuel_delta": len(parsed.state_fuels) - len(sf_db),
        }

    if apply_writes and not dry_run:
        msg = (
            "Destructive replay writes are intentionally disabled; "
            "fix parser and run a normal ingest or manual backfill."
        )
        raise ValueError(msg)

    return report
