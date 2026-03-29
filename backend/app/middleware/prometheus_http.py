from __future__ import annotations

import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.observability.metrics import REQUEST_LATENCY, REQUESTS_TOTAL, path_group


class PrometheusHTTPMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        if request.url.path.endswith("/internal/metrics"):
            return await call_next(request)
        start = time.perf_counter()
        response = await call_next(request)
        elapsed = time.perf_counter() - start
        pg = path_group(request.url.path)
        REQUEST_LATENCY.labels(request.method, pg).observe(elapsed)
        REQUESTS_TOTAL.labels(request.method, pg, str(response.status_code)).inc()
        return response
