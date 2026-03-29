"""Admin operational endpoints (re-fetch / re-parse hooks)."""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_admin
from app.celery_app import celery_app
from app.core.config import get_settings
from app.core.limiter import limiter
from app.database import get_db
from app.models.data_quality import DataQualityFinding
from app.models.provider import SourceProvider
from app.models.user import User
from app.schemas.api import DataQualityFindingPublic, ProviderPatch

router = APIRouter(prefix="/ops", tags=["ops"])


@router.post("/providers/{code}/refetch")
@limiter.limit("30/hour")
async def refetch_provider(
    request: Request,
    code: str,
    _: Annotated[User, Depends(require_admin)],
) -> dict:
    settings = get_settings()
    if code == "aaa" and not settings.aaa_ingestion_enabled:
        raise HTTPException(status_code=400, detail="AAA ingestion is disabled by configuration")
    if code not in {"eia", "opec", "aaa"}:
        raise HTTPException(status_code=400, detail="Unknown provider")
    rid = getattr(request.state, "request_id", None)
    async_result = celery_app.send_task("ingest_provider", args=[code, rid])
    return {"task_id": async_result.id, "provider": code, "correlation_id": rid}


@router.patch("/providers/{code}")
async def patch_provider(
    code: str,
    body: ProviderPatch,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
) -> dict:
    sp = await db.scalar(select(SourceProvider).where(SourceProvider.code == code))
    if sp is None:
        raise HTTPException(status_code=404, detail="Unknown provider")
    if body.is_enabled is not None:
        sp.is_enabled = body.is_enabled
        if body.is_enabled:
            sp.consecutive_failures = 0
            sp.circuit_open_until = None
            sp.schema_drift_failures = 0
            sp.auto_disabled_at = None
            sp.auto_disabled_reason = None
    await db.commit()
    return {"code": code, "is_enabled": sp.is_enabled}


@router.post("/alerts/evaluate-now")
async def evaluate_alerts_now(_: Annotated[User, Depends(require_admin)]) -> dict:
    async_result = celery_app.send_task("evaluate_alert_rules")
    return {"task_id": async_result.id}


@router.get("/data-quality/findings", response_model=list[DataQualityFindingPublic])
async def list_data_quality_findings(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
    open_only: bool = Query(default=True),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[DataQualityFinding]:
    q = select(DataQualityFinding).order_by(desc(DataQualityFinding.created_at)).limit(limit)
    if open_only:
        q = q.where(
            DataQualityFinding.cleared_at.is_(None),
            DataQualityFinding.acknowledged_at.is_(None),
        )
    return list((await db.scalars(q)).all())


@router.patch("/data-quality/findings/{finding_id}/acknowledge")
async def acknowledge_data_quality_finding(
    finding_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[User, Depends(require_admin)],
) -> dict:
    row = await db.get(DataQualityFinding, finding_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Not found")
    row.acknowledged_at = datetime.now(tz=UTC)
    row.acknowledged_by_user_id = user.id
    await db.commit()
    return {"id": finding_id, "acknowledged": True}


@router.post("/data-quality/run-now")
@limiter.limit("20/hour")
async def run_data_quality_now(
    request: Request,
    _: Annotated[User, Depends(require_admin)],
) -> dict:
    async_result = celery_app.send_task("run_data_quality_checks")
    return {"task_id": async_result.id}
