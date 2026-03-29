"""Shared SlowAPI limiter; use SLOWAPI_STORAGE_URI=redis://... for multi-instance APIs."""

from __future__ import annotations

from typing import Any

from slowapi import Limiter
from slowapi.util import get_remote_address
from starlette.requests import Request


def _key_func(request: Request) -> str:
    from app.core.config import AppEnvironment, get_settings

    s = get_settings()
    if (
        s.environment != AppEnvironment.production
        and s.rate_limit_bypass_header_name
        and s.rate_limit_bypass_secret
    ):
        hv = request.headers.get(s.rate_limit_bypass_header_name)
        if hv == s.rate_limit_bypass_secret:
            return f"bypass:{get_remote_address(request)}"
    return get_remote_address(request)


def _build_limiter() -> Limiter:
    from app.core.config import get_settings

    s = get_settings()
    kwargs: dict[str, Any] = {"key_func": _key_func, "default_limits": [], "headers_enabled": True}
    uri = (s.slowapi_storage_uri or "").strip()
    if uri and uri not in ("memory://", "none"):
        kwargs["storage_uri"] = uri
    return Limiter(**kwargs)


limiter = _build_limiter()
