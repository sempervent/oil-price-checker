# RC maturation audit (2026-03)

## Prior residual risks (from last pass)

| Risk | Treatment this pass |
|------|---------------------|
| SPA token storage vs XSS | Refresh → httpOnly cookie; access JWT memory-only; CSRF for mutations |
| Denylist tied to Redis | `revoked_access_jtis` in Postgres (checked before Redis in `deps.py`) |
| Single Beat writer | Documented in `distributed-scheduling-model.md`; dedup lock mitigates duplicate tasks |
| HTML/XML fragility | Replay CLI + `xml_text`/`html_text` storage; auto-quarantine on parse drift streak |

## Rate limiting

- **Was**: in-memory SlowAPI → **Now**: Redis URI in Compose + `get_limiter` proxy for test cache clears.

## Celery / ingestion

- **Correlation**: second arg to `ingest_provider`, column on `ingestion_runs`.
- **Dedup**: Redis key per provider for short TTL.
- **Drift**: `schema_drift_failures` + auto `is_enabled=false` at threshold; admin reset on PATCH enable.

## Testing

- **Contract**: httpx client, env-gated.
- **E2E**: Playwright lifecycle against nginx frontend.

## Mandatory vs optional

- **Mandatory (done)**: cookie session model, PG revocation, Redis rate limit config for compose, replay CLI, correlation, contract + e2e scaffolding, scheduling docs.
- **Strongly recommended (done)**: Ops UI parser/quarantine surfacing, canonical note on gas API.
- **Optional (not done)**: OTel exporter, Beat leader election script, destructive replay writes.
