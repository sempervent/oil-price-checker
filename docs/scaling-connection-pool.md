# Scaling posture (minimal, honest)

## API instances (horizontal)

- **Stateless:** JWT access tokens are validated with **Postgres revocation** + optional **Redis** denylist accelerator; no in-memory session affinity required for API **authorization** correctness.
- **Refresh cookies + CSRF:** Any instance can validate CSRF and refresh rotation as long as **all instances share the same** `SECRET_KEY`, DB, and Redis (SlowAPI + Celery broker).
- **Sticky sessions:** Not required for this design; load balancers can use round-robin.

## Connection pool (`DATABASE_POOL_SIZE`, `DATABASE_MAX_OVERFLOW`)

- Async SQLAlchemy pool defaults are set in code (`app/database.py`); sync Celery paths use the same settings (`app/db_sync.py`).
- **Rule of thumb:** `pool_size × API replicas + worker processes` must stay **below** Postgres `max_connections` minus admin overhead.
- Example: 2 API containers × 5 pool + 10 overflow = up to 30 connections each if burst — tune down before adding replicas.

## Celery workers

- **Safe to scale workers** for CPU-bound tasks; **ingestion** uses **Redis locks + dedup** to reduce duplicate overlapping runs (see `CELERY_INGEST_DEDUP_TTL_SECONDS` and ingestion sync).
- **Beat:** still **one active scheduler** per environment unless you add leader election (documented in `docs/deployment-guide.md`).

## Traefik

- Multiple Traefik instances behind the same LB work if they share **the same dynamic config** and **ACME storage** (or use DNS-01 with shared storage). For a single VPS, one Traefik is enough.

## What fails first under load

1. **Postgres connections** or disk I/O.  
2. **Redis** memory / eviction if used for rate limits + Celery.  
3. **Upstream provider rate limits** (EIA/AAA/OPEC), not your app.

## CDN / WAF

This stack does **not** replace a **WAF** or **CDN**. For internet-facing auth endpoints, consider Cloudflare (or similar) for bot management, WAF rules, and edge caching **only** for static assets.
