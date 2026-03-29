# Distributed scheduling model

## Celery Beat

**Assumption: a single Beat process** schedules periodic tasks. Running **multiple Beat instances** with the same schedule will **duplicate** task submissions unless an external leader election is added (not shipped in this repo).

### Enforcement options

1. **Deployment contract**: one `celery-beat` replica in orchestrator.
2. **Redis leader lock** (optional extension): wrap beat entrypoint with `SET beat:leader NX EX <ttl>` and exit or sleep if not leader.

## Workers

- Multiple **workers** are supported; tasks should be **idempotent**.
- **Ingestion**: Redis lock `opt:ingest_lock:{provider}` prevents overlapping runs for the same provider.
- **Dedup**: `opt:celery_ingest_dedup:{provider}` (TTL `CELERY_INGEST_DEDUP_TTL_SECONDS`, default 300s) drops duplicate task invocations within the window (retry storms / duplicate beat ticks).

## Alert evaluation

`evaluate_alert_rules` has no distributed lock; multiple beats would duplicate evaluations. Keep **single Beat** or add a Redis lock similar to ingestion.

## Correlation

Manual/API-triggered ingests pass `X-Request-ID` into Celery as the second positional arg (`correlation_id`), stored on `ingestion_runs` for ops tracing.
