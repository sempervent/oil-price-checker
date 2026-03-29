"""Postgres-backed access JWT jti revocation (durable beyond Redis)."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.revoked_access_jti import RevokedAccessJti


async def revoke_access_jti_db(session: AsyncSession, jti: str, expires_at: datetime) -> None:
    session.add(RevokedAccessJti(jti=jti, expires_at=expires_at))


async def is_access_jti_revoked_db(session: AsyncSession, jti: str) -> bool:
    now = datetime.now(tz=UTC)
    row = await session.scalar(
        select(RevokedAccessJti.jti).where(
            RevokedAccessJti.jti == jti,
            RevokedAccessJti.expires_at > now,
        )
    )
    return row is not None


async def purge_expired_revoked_jtis(session: AsyncSession) -> int:
    """Optional maintenance: remove expired rows."""
    now = datetime.now(tz=UTC)
    res = await session.execute(delete(RevokedAccessJti).where(RevokedAccessJti.expires_at <= now))
    return res.rowcount or 0
