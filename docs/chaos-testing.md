# Chaos and failure drills

Use these **only** against non-production or explicitly approved environments. Expect brief outages and noisy logs.

## Script

```bash
make chaos
# or
bash scripts/chaos_test.sh
```

Set `COMPOSE_FILE` to point at prod compose if you must exercise that stack (not recommended without approval):

```bash
COMPOSE_FILE=ops/docker-compose.prod.yml bash scripts/chaos_test.sh
```

## What the script does

1. **Redis `FLUSHALL`** — Clears rate-limit buckets, any Redis-backed ephemeral state, and Celery result backend if configured on the same DB index. Expect: spike in 429s until buckets refill; ingestion dedup locks disappear until next run pattern stabilizes.
2. **Postgres restart** — In-flight transactions abort; Celery tasks may fail and retry per task semantics. Expect: failed ingestion rows in history; idempotent retries should not create duplicate primary keys where `ON CONFLICT` applies.
3. **Celery worker restart** — Tasks in progress may be redelivered (at-least-once). Expect: logs with correlation IDs; duplicate guardrails must hold.

## Expected healthy outcomes

- API `/api/v1/health/live` or `/health/live` returns 200 after Postgres is ready.
- No silent corruption: bad rows should be absent or quarantined with explicit provider/parser errors.
- Structured logs include `correlation_id` / request id where wired.

## Manual extras (not automated here)

- **Provider timeout:** block egress to a provider IP in a lab firewall or use a broken `HTTP_PROXY`; expect circuit / failure counters to rise.
- **Malformed payload:** replay a captured bad payload with `opt-cli replay-payload` (see `docs/parser-replay-runbook.md`); expect quarantine or parse failure, not mixed good/bad commits.
- **Empty dataset:** provider returns 200 + `[]`; expect zero rows ingested and a visible run status, not a crash.

## Non-negotiables (read after each drill)

1. **Redis outage** — Documented in `docs/deployment-reality-audit.md`: rate limiting may fail closed or open depending on limiter wiring; revocation accelerator may be stale until Redis returns; Postgres remains source of truth for revocation.
2. **Postgres restart during ingestion** — Task fails; worker should not claim success; retry after DB up.
3. **Garbage provider 24h** — Drift counters / auto-disable paths should surface in Ops UI and metrics; data quality findings may flag cross-source anomalies.
4. **2× Celery workers** — Dedup locks / idempotent upserts must prevent double-insert races.
5. **Replay CLI** — Parse-only path must not mutate production tables unless explicitly invoked with write flags (see CLI help).
