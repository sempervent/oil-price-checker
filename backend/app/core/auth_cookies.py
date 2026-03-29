"""httpOnly refresh cookie + CSRF cookie helpers."""

from __future__ import annotations

from fastapi import Response

from app.core.config import AppEnvironment, get_settings

REFRESH_COOKIE_NAME = "opt_refresh"
CSRF_COOKIE_NAME = "opt_csrf"


def use_refresh_cookie() -> bool:
    s = get_settings()
    return s.auth_refresh_cookie_enabled and s.environment != AppEnvironment.test


def refresh_cookie_path(api_prefix: str) -> str:
    """Restrict cookie to API subtree (must cover /auth/* endpoints)."""
    return api_prefix.rstrip("/") or "/api/v1"


def attach_refresh_cookie(response: Response, raw_refresh: str, max_age_seconds: int) -> None:
    s = get_settings()
    if not use_refresh_cookie():
        return
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=raw_refresh,
        path=refresh_cookie_path(s.api_v1_prefix),
        httponly=True,
        secure=s.auth_cookie_secure,
        samesite=s.auth_cookie_samesite,
        max_age=max_age_seconds,
    )


def clear_refresh_cookie(response: Response) -> None:
    s = get_settings()
    response.delete_cookie(
        REFRESH_COOKIE_NAME,
        path=refresh_cookie_path(s.api_v1_prefix),
    )


def attach_csrf_cookie(response: Response, token: str, max_age_seconds: int = 3600) -> None:
    s = get_settings()
    if not s.auth_csrf_enabled or s.environment == AppEnvironment.test:
        return
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=token,
        path="/",
        httponly=False,
        secure=s.auth_cookie_secure,
        samesite=s.auth_cookie_samesite,
        max_age=max_age_seconds,
    )
