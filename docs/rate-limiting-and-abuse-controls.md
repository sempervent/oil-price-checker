# Rate limiting and abuse controls

## Implementation

- **SlowAPI** with optional **Redis** storage via `SLOWAPI_STORAGE_URI` (e.g. `redis://redis:6379/2`).
- **Without Redis** (empty URI or `memory://`), limits are **per API process** — unsafe for horizontal scale.
- **Compose default**: backend sets `SLOWAPI_STORAGE_URI` so multiple uvicorn workers share counters.

## Key function

`app/core/limiter.py` uses `get_remote_address` unless a **dev-only bypass** matches (non-production only):

- `RATE_LIMIT_BYPASS_HEADER_NAME` + `RATE_LIMIT_BYPASS_SECRET` — requests with matching header use a separate bucket key (`bypass:…`).
- **Production** rejects `RATE_LIMIT_BYPASS_SECRET` at settings validation time.

## Representative limits (see route decorators)

| Area | Example limit |
|------|----------------|
| Signup | `10/hour` |
| Login | `30/minute` |
| Refresh | `60/minute` |
| Manual ingest / refetch | `30/hour` |

SlowAPI can emit rate-limit headers when `headers_enabled=True`.

## Tuning

- Increase Redis DB index if colliding with Celery/broker keys.
- For very high signup volume, raise limits or add CAPTCHA (not in-repo).
