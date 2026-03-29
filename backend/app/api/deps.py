from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import AppEnvironment, get_settings
from app.core.redis_client import is_access_jti_denied
from app.core.security import decode_access_token
from app.database import get_db
from app.models.enums import AccountApprovalStatus, UserRole
from app.models.user import User
from app.services.access_revocation import is_access_jti_revoked_db

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user_optional(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> User | None:
    if creds is None or not creds.credentials:
        return None
    parsed = decode_access_token(creds.credentials)
    if parsed is None:
        return None
    email, jti = parsed
    settings = get_settings()
    if settings.environment != AppEnvironment.test:
        if await is_access_jti_revoked_db(db, jti):
            return None
    if settings.token_denylist_enabled and settings.environment != AppEnvironment.test:
        if await is_access_jti_denied(jti):
            return None
    user = await db.scalar(select(User).where(User.email == email))
    if user is None:
        return None
    if user.approval_status != AccountApprovalStatus.approved:
        return None
    if not user.is_active:
        return None
    request.state.auth_email = email
    request.state.auth_jti = jti
    return user


async def get_current_user(
    user: Annotated[User | None, Depends(get_current_user_optional)],
) -> User:
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return user


async def require_admin(user: Annotated[User, Depends(get_current_user)]) -> User:
    if user.role != UserRole.admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin only")
    return user
