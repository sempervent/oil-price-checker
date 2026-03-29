import secrets
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Body, Depends, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_current_user_optional
from app.core.auth_cookies import (
    REFRESH_COOKIE_NAME,
    attach_csrf_cookie,
    attach_refresh_cookie,
    clear_refresh_cookie,
    use_refresh_cookie,
)
from app.core.config import get_settings
from app.core.limiter import limiter
from app.core.password_policy import validate_password
from app.core.redis_client import deny_access_jti
from app.core.security import (
    access_token_expires_at,
    access_token_ttl_seconds,
    decode_access_token,
    verify_password,
)
from app.database import get_db
from app.models.audit import AuditLog
from app.models.enums import AccountApprovalStatus
from app.models.user import User
from app.observability.metrics import AUTH_FAILURES
from app.schemas.api import LoginRequest, LogoutRequest, RefreshRequest, SignupRequest, TokenResponse, UserPublic
from app.services.access_revocation import revoke_access_jti_db
from app.services.auth_service import (
    clear_login_failures,
    create_pending_user,
    issue_token_pair,
    record_failed_login_for_user,
    refresh_access_token,
    revoke_all_refresh_for_user,
    revoke_refresh_token_raw,
)

router = APIRouter(prefix="/auth", tags=["auth"])
_logout_bearer = HTTPBearer(auto_error=False)


def _token_json_response(tokens: TokenResponse, raw_refresh: str) -> JSONResponse:
    settings = get_settings()
    body = tokens.model_dump(mode="json")
    if use_refresh_cookie():
        body["refresh_token"] = None
    resp = JSONResponse(content=body)
    if use_refresh_cookie():
        max_age = int(settings.refresh_token_expire_days * 86400)
        attach_refresh_cookie(resp, raw_refresh, max_age_seconds=max_age)
    return resp


@router.get("/csrf")
async def auth_csrf(response: Response) -> dict[str, str]:
    settings = get_settings()
    token = secrets.token_urlsafe(32)
    attach_csrf_cookie(response, token, max_age_seconds=7200)
    return {"csrf_token": token}


@router.post("/signup", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
@limiter.limit("5/hour")
async def signup(
    request: Request,
    body: SignupRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    settings = get_settings()
    try:
        validate_password(body.password, settings.environment)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    try:
        user = await create_pending_user(db, body.email, body.password, body.full_name)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if settings.smtp_host:
        pass
    await db.commit()
    await db.refresh(user)
    return user


@router.post("/login")
@limiter.limit("10/minute")
async def login(
    request: Request,
    body: LoginRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> JSONResponse:
    now = datetime.now(tz=UTC)
    user = await db.scalar(select(User).where(User.email == body.email))
    if user is None or not verify_password(body.password, user.password_hash):
        if user is not None:
            await record_failed_login_for_user(db, user)
            await db.commit()
        AUTH_FAILURES.labels(reason="bad_credentials").inc()
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if user.locked_until and user.locked_until > now:
        AUTH_FAILURES.labels(reason="locked").inc()
        raise HTTPException(status_code=423, detail="Account temporarily locked")
    if user.approval_status != AccountApprovalStatus.approved:
        AUTH_FAILURES.labels(reason="not_approved").inc()
        raise HTTPException(status_code=403, detail="Account pending admin approval")
    if not user.is_active:
        AUTH_FAILURES.labels(reason="inactive").inc()
        raise HTTPException(status_code=403, detail="Inactive account")
    await clear_login_failures(db, user)
    tokens = await issue_token_pair(db, user)
    raw_refresh = tokens.refresh_token
    assert raw_refresh is not None
    await db.commit()
    return _token_json_response(tokens, raw_refresh)


@router.post("/refresh")
@limiter.limit("30/minute")
async def refresh_tokens(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    body: Annotated[RefreshRequest | None, Body()] = None,
) -> JSONResponse:
    raw_refresh: str | None = None
    if use_refresh_cookie():
        raw_refresh = request.cookies.get(REFRESH_COOKIE_NAME)
    if not raw_refresh and body and body.refresh_token:
        raw_refresh = body.refresh_token
    if not raw_refresh:
        AUTH_FAILURES.labels(reason="refresh_invalid").inc()
        raise HTTPException(status_code=401, detail="Missing refresh token")
    tokens = await refresh_access_token(db, raw_refresh)
    if tokens is None:
        AUTH_FAILURES.labels(reason="refresh_invalid").inc()
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    new_raw = tokens.refresh_token
    assert new_raw is not None
    await db.commit()
    return _token_json_response(tokens, new_raw)


@router.get("/me", response_model=UserPublic)
async def me(user: Annotated[User, Depends(get_current_user)]) -> User:
    return user


@router.post("/logout")
async def logout(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[User | None, Depends(get_current_user_optional)],
    body: LogoutRequest | None = None,
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(_logout_bearer)] = None,
) -> JSONResponse:
    response = JSONResponse(content={"ok": True})
    if use_refresh_cookie():
        clear_refresh_cookie(response)

    if user is not None:
        await revoke_all_refresh_for_user(db, user.id)
        if creds and creds.credentials:
            parsed = decode_access_token(creds.credentials)
            if parsed:
                _email, jti = parsed
                exp = access_token_expires_at(creds.credentials)
                await revoke_access_jti_db(db, jti, exp)
                ttl = access_token_ttl_seconds(creds.credentials)
                await deny_access_jti(jti, ttl)
        db.add(
            AuditLog(
                actor_user_id=user.id,
                action="logout",
                resource_type="session",
                details=None,
            )
        )
    elif body and body.refresh_token:
        await revoke_refresh_token_raw(db, body.refresh_token)
    await db.commit()
    return response
