from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from app.core.config import AppEnvironment, get_settings

if TYPE_CHECKING:
    import redis.asyncio as aioredis

logger = logging.getLogger(__name__)
_client: "aioredis.Redis | None" = None


async def get_redis() -> "aioredis.Redis | None":
    global _client
    settings = get_settings()
    if settings.environment == AppEnvironment.test:
        return None
    if _client is None:
        try:
            import redis.asyncio as aioredis

            _client = aioredis.from_url(settings.redis_url, decode_responses=True)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Redis client init failed: %s", exc)
            return None
    return _client


async def deny_access_jti(jti: str, ttl_seconds: int) -> None:
    r = await get_redis()
    if r is None:
        return
    try:
        await r.setex(f"opt:deny:jti:{jti}", ttl_seconds, "1")
    except Exception as exc:  # noqa: BLE001
        logger.warning("deny_access_jti failed: %s", exc)


async def is_access_jti_denied(jti: str) -> bool:
    r = await get_redis()
    if r is None:
        return False
    try:
        val = await r.get(f"opt:deny:jti:{jti}")
        return val is not None
    except Exception as exc:  # noqa: BLE001
        logger.warning("is_access_jti_denied failed: %s", exc)
        return False


def try_acquire_ingest_lock(provider_code: str, ttl_seconds: int = 1800) -> bool:
    """Best-effort distributed lock for Celery ingestion (sync Redis)."""
    settings = get_settings()
    try:
        import redis as redis_sync

        r = redis_sync.from_url(settings.redis_url)
        ok = bool(r.set(f"opt:ingest_lock:{provider_code}", "1", nx=True, ex=ttl_seconds))
        r.close()
        return ok
    except Exception as exc:  # noqa: BLE001
        logger.warning("ingest lock unavailable, proceeding without lock: %s", exc)
        return True


def try_acquire_celery_ingest_dedup(provider_code: str, ttl_seconds: int) -> bool:
    """Skip duplicate ingest task invocations within ttl (multi-worker / retry storms)."""
    settings = get_settings()
    if ttl_seconds <= 0:
        return True
    try:
        import redis as redis_sync

        r = redis_sync.from_url(settings.redis_url)
        ok = bool(
            r.set(f"opt:celery_ingest_dedup:{provider_code}", "1", nx=True, ex=ttl_seconds)
        )
        r.close()
        return ok
    except Exception as exc:  # noqa: BLE001
        logger.warning("ingest dedup unavailable, proceeding: %s", exc)
        return True


def release_ingest_lock(provider_code: str) -> None:
    settings = get_settings()
    try:
        import redis as redis_sync

        r = redis_sync.from_url(settings.redis_url)
        r.delete(f"opt:ingest_lock:{provider_code}")
        r.close()
    except Exception:  # noqa: BLE001
        pass
