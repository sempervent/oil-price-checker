from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.models.approval import AccountApproval
from app.models.enums import AccountApprovalStatus
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.schemas.api import TokenResponse


async def create_pending_user(
    session: AsyncSession, email: str, password: str, full_name: str | None
) -> User:
    existing = await session.scalar(select(User).where(User.email == email))
    if existing is not None:
        msg = "Email already registered"
        raise ValueError(msg)
    user = User(
        email=email,
        password_hash=hash_password(password),
        full_name=full_name,
        approval_status=AccountApprovalStatus.pending,
    )
    session.add(user)
    await session.flush()
    session.add(AccountApproval(user_id=user.id, status=AccountApprovalStatus.pending))
    return user


async def authenticate_user(session: AsyncSession, email: str, password: str) -> User | None:
    user = await session.scalar(select(User).where(User.email == email))
    if user is None:
        return None
    now = datetime.now(tz=UTC)
    if user.locked_until and user.locked_until > now:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


async def record_failed_login_for_user(session: AsyncSession, user: User) -> None:
    settings = get_settings()
    user.failed_login_count += 1
    if user.failed_login_count >= settings.login_max_attempts:
        user.locked_until = datetime.now(tz=UTC) + timedelta(minutes=settings.login_lockout_minutes)


async def clear_login_failures(session: AsyncSession, user: User) -> None:
    user.failed_login_count = 0
    user.locked_until = None


async def issue_token_pair(session: AsyncSession, user: User) -> TokenResponse:
    settings = get_settings()
    family_id = RefreshToken.new_family_id()
    raw_refresh = generate_refresh_token()
    token_hash = hash_refresh_token(raw_refresh)
    expires_at = datetime.now(tz=UTC) + timedelta(days=settings.refresh_token_expire_days)
    row = RefreshToken(
        user_id=user.id,
        token_hash=token_hash,
        family_id=family_id,
        expires_at=expires_at,
    )
    session.add(row)
    await session.flush()
    access_token, _jti = create_access_token(user.email)
    return TokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        expires_in=settings.access_token_expire_minutes * 60,
    )


async def refresh_access_token(session: AsyncSession, raw_refresh: str) -> TokenResponse | None:
    settings = get_settings()
    token_hash = hash_refresh_token(raw_refresh)
    row = await session.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
    if row is None:
        return None
    now = datetime.now(tz=UTC)
    if row.expires_at < now:
        return None

    if row.revoked_at is not None:
        await _revoke_refresh_family(session, row.family_id)
        return None

    user = await session.get(User, row.user_id)
    if (
        user is None
        or user.approval_status != AccountApprovalStatus.approved
        or not user.is_active
    ):
        return None

    row.revoked_at = now
    new_raw = generate_refresh_token()
    new_hash = hash_refresh_token(new_raw)
    new_row = RefreshToken(
        user_id=user.id,
        token_hash=new_hash,
        family_id=row.family_id,
        expires_at=now + timedelta(days=settings.refresh_token_expire_days),
    )
    session.add(new_row)
    await session.flush()
    row.replaced_by_id = new_row.id
    access_token, _ = create_access_token(user.email)
    return TokenResponse(
        access_token=access_token,
        refresh_token=new_raw,
        expires_in=settings.access_token_expire_minutes * 60,
    )


async def _revoke_refresh_family(session: AsyncSession, family_id: str) -> None:
    now = datetime.now(tz=UTC)
    await session.execute(
        update(RefreshToken)
        .where(RefreshToken.family_id == family_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )


async def revoke_all_refresh_for_user(session: AsyncSession, user_id: int) -> None:
    now = datetime.now(tz=UTC)
    await session.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )


async def revoke_refresh_token_raw(session: AsyncSession, raw_refresh: str) -> bool:
    token_hash = hash_refresh_token(raw_refresh)
    row = await session.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
    if row is None:
        return False
    row.revoked_at = datetime.now(tz=UTC)
    return True
