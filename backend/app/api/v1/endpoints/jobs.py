from typing import Annotated

import asyncio

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_admin
from app.celery_app import celery_app
from app.core.limiter import limiter
from app.database import get_db
from app.models.ingestion import IngestionRun
from app.models.provider import SourceProvider
from app.models.user import User

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("/ingestion")
async def list_ingestion(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
) -> list[dict]:
    stmt = (
        select(IngestionRun, SourceProvider)
        .join(SourceProvider, IngestionRun.source_provider_id == SourceProvider.id)
        .order_by(desc(IngestionRun.started_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    result = await db.execute(stmt)
    out: list[dict] = []
    for run, prov in result.all():
        out.append(
            {
                "id": run.id,
                "provider_code": prov.code,
                "status": run.status,
                "started_at": run.started_at,
                "completed_at": run.completed_at,
                "records_ingested": run.records_ingested,
                "error_message": run.error_message,
                "correlation_id": run.correlation_id,
                "trigger_source": run.trigger_source,
            }
        )
    return out


@router.post("/ingestion/trigger")
@limiter.limit("30/hour")
async def trigger_ingestion(
    request: Request,
    provider_code: str = Query(..., min_length=2),
    _: Annotated[User, Depends(require_admin)],
) -> dict:
    rid = getattr(request.state, "request_id", None)
    async_result = celery_app.send_task("ingest_provider", args=[provider_code, rid])
    return {"task_id": async_result.id, "provider": provider_code, "correlation_id": rid}


@router.get("/celery/ping")
async def celery_ping(_: Annotated[User, Depends(require_admin)]) -> dict:
    async_result = celery_app.send_task("ping")
    try:
        val = await asyncio.to_thread(async_result.get, 5.0)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=503, detail=f"Celery unreachable: {exc}") from exc
    return {"result": val}
