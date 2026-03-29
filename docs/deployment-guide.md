# Production deployment guide

For **local Docker**, the dev stack uses **Traefik on port 9567** as the single entry (see [`local-ingress-routing.md`](local-ingress-routing.md)). Production-like Compose remains `ops/docker-compose.prod.yml` (TLS nginx edge).

## Prerequisites

- PostgreSQL 16+ with PostGIS
- Redis 7+
- Secret store for `SECRET_KEY`, DB passwords, `EIA_API_KEY`
- TLS termination (reverse proxy or load balancer) in front of API and SPA

## API service

1. Set `ENVIRONMENT=production`.
2. Set `SECRET_KEY` (≥32 chars, not a known weak default).
3. Set strong `SEED_ADMIN_PASSWORD` **or** disable bootstrap admin and create admin via break-glass procedure.
4. Run `alembic upgrade head` before starting Uvicorn.
5. Run `opt-cli bootstrap` once (idempotent) or use migration-only + manual seed.
6. Start `uvicorn app.main:app` behind a process manager with **`--proxy-headers`** and an explicit **`--forwarded-allow-ips`** list matching your edge (the Docker image defaults to trusting forwarded headers when `UVICORN_FORWARDED_ALLOW_IPS` is set).

## Workers

- Celery worker: same image/env as API (DB + Redis URLs).
- Celery beat: **single active scheduler** per logical environment unless you add leader election / Redis lock for beat (not included).

## Frontend

- Build static assets (`npm run build`).
- Serve via CDN or nginx; proxy `/api` and optionally `/health` to the API origin.
- Do **not** expose `/internal/metrics` on the public internet; scrape from monitoring VPC only.

## TLS

Terminate TLS at the edge; forward `X-Forwarded-Proto` if the app ever needs absolute URL generation. JWT cookies are not the default transport; Bearer tokens in SPA remain subject to XSS — keep CSP strict on any HTML shells.

## Health checks

- Liveness: `GET /api/v1/health/live`
- Readiness: `GET /api/v1/health/ready` with `READINESS_CHECK_MIGRATIONS=true` once migrations are applied in init containers.
