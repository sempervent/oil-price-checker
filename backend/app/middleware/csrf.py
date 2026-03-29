"""Double-submit CSRF for cookie-authenticated browser flows (defense in depth)."""

from __future__ import annotations

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.auth_cookies import CSRF_COOKIE_NAME
from app.core.config import AppEnvironment, get_settings


class CsrfProtectionMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        settings = get_settings()
        if not settings.auth_csrf_enabled or settings.environment == AppEnvironment.test:
            return await call_next(request)

        method = request.method.upper()
        if method in ("GET", "HEAD", "OPTIONS"):
            return await call_next(request)

        prefix = settings.api_v1_prefix.rstrip("/") or "/api/v1"
        path = request.url.path
        if not path.startswith(prefix + "/") and path != prefix:
            return await call_next(request)

        exempt_paths = {
            f"{prefix}/auth/login",
            f"{prefix}/auth/signup",
            f"{prefix}/auth/csrf",
            f"{prefix}/auth/refresh",
        }
        if path in exempt_paths:
            return await call_next(request)

        header = request.headers.get("X-CSRF-Token")
        cookie = request.cookies.get(CSRF_COOKIE_NAME)
        if not header or not cookie or header != cookie:
            rid = getattr(request.state, "request_id", None)
            return JSONResponse(
                status_code=403,
                content={
                    "error": {
                        "code": "CSRF_VALIDATION_FAILED",
                        "message": "Missing or invalid CSRF token",
                        "request_id": rid,
                    }
                },
            )

        return await call_next(request)
