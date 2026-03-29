import asyncio
import logging
from typing import Annotated, Any

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.database import AsyncSessionLocal, get_db
from app.models.user import User

router = APIRouter(tags=["health"])
logger = logging.getLogger(__name__)


@router.get("/health/live")
async def live() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/health/ready")
async def ready() -> dict[str, Any]:
    settings = get_settings()
    db_ok = False
    redis_ok = False
    migrations_ok = True
    migration_version: str | None = None
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
            db_ok = True
            if settings.readiness_check_migrations:
                try:
                    migration_version = await session.scalar(
                        text("SELECT version_num FROM alembic_version LIMIT 1")
                    )
                    migrations_ok = migration_version is not None and str(migration_version).strip() != ""
                except Exception as exc:  # noqa: BLE001
                    logger.warning("Migration version check failed: %s", exc)
                    migrations_ok = False
    except Exception as exc:  # noqa: BLE001
        logger.warning("DB readiness check failed: %s", exc)
    try:
        import redis.asyncio as aioredis

        async with aioredis.from_url(str(settings.redis_url)) as r:
            redis_ok = bool(await r.ping())
    except Exception as exc:  # noqa: BLE001
        logger.warning("Redis readiness check failed: %s", exc)

    components = {
        "database": db_ok,
        "redis": redis_ok,
        "migrations": migrations_ok if settings.readiness_check_migrations else None,
        "migration_version": migration_version,
    }
    core_ok = db_ok and redis_ok
    if settings.readiness_check_migrations:
        core_ok = core_ok and migrations_ok
    status = "ok" if core_ok else "degraded"
    return {"status": status, "components": components}


@router.get("/health/full")
async def full_health(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_user)],
) -> dict[str, Any]:
    celery_ok = False
    try:
        from app.celery_app import celery_app

        async_result = celery_app.send_task("ping")
        res = await asyncio.to_thread(async_result.get, 3.0)
        celery_ok = res == "pong"
    except Exception as exc:  # noqa: BLE001
        logger.info("Celery check failed: %s", exc)
    providers: list[dict[str, Any]] = []
    try:
        from sqlalchemy import select

        from app.models.provider import SourceProvider

        rows = (await db.scalars(select(SourceProvider))).all()
        for p in rows:
            providers.append(
                {
                    "code": p.code,
                    "last_success": p.last_successful_fetch_at.isoformat()
                    if p.last_successful_fetch_at
                    else None,
                    "last_error": p.last_error,
                    "consecutive_failures": p.consecutive_failures,
                    "circuit_open_until": p.circuit_open_until.isoformat()
                    if p.circuit_open_until
                    else None,
                }
            )
    except Exception as exc:  # noqa: BLE001
        providers = [{"error": str(exc)}]
    return {"celery": celery_ok, "providers": providers}
