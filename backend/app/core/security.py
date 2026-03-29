from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import get_settings

# Argon2id preferred for new hashes; bcrypt verified for legacy rows.
pwd_context = CryptContext(
    schemes=["argon2", "bcrypt"],
    deprecated="auto",
)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def hash_password(plain: str) -> str:
    return pwd_context.hash(plain, scheme="argon2")


def hash_refresh_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def generate_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def create_access_token(subject: str, jti: str | None = None) -> tuple[str, str]:
    settings = get_settings()
    token_jti = jti or str(uuid.uuid4())
    expire = datetime.now(tz=UTC) + timedelta(minutes=settings.access_token_expire_minutes)
    to_encode = {"sub": subject, "exp": expire, "jti": token_jti, "typ": "access"}
    token = jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)
    return token, token_jti


def decode_access_token(token: str) -> tuple[str, str] | None:
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        if payload.get("typ") != "access":
            return None
        sub = payload.get("sub")
        jti = payload.get("jti")
        if sub is None or jti is None or not isinstance(sub, str) or not isinstance(jti, str):
            return None
        return sub, jti
    except JWTError:
        return None


def access_token_expires_at(token: str) -> datetime:
    """UTC expiry for durable jti revocation rows."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm],
            options={"verify_exp": False},
        )
        exp = payload.get("exp")
        if exp is not None:
            return datetime.fromtimestamp(int(exp), tz=UTC)
    except (JWTError, OSError, ValueError, TypeError):
        pass
    return datetime.now(tz=UTC) + timedelta(minutes=settings.access_token_expire_minutes)


def access_token_ttl_seconds(token: str) -> int:
    """Remaining lifetime for denylist TTL (floor 60s)."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm],
            options={"verify_exp": False},
        )
        exp = payload.get("exp")
        if exp is None:
            return settings.access_token_expire_minutes * 60
        exp_dt = datetime.fromtimestamp(int(exp), tz=UTC)
        secs = int((exp_dt - datetime.now(tz=UTC)).total_seconds())
        return max(60, min(secs, settings.access_token_expire_minutes * 60 + 60))
    except (JWTError, OSError, ValueError, TypeError):
        return settings.access_token_expire_minutes * 60
