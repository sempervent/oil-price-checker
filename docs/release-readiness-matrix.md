# Release readiness matrix

| Capability | Status | Evidence (tests/docs/files) | Blocking issues |
|------------|--------|------------------------------|-----------------|
| httpOnly refresh + in-memory access JWT | Done | `docs/session-auth-architecture.md`, `auth.py`, `frontend/src/stores/session.ts`, `useApi.ts` | Cross-origin SPA needs `SameSite=None` + CORS tuning |
| CSRF for mutating API calls | Done | `middleware/csrf.py`, `GET /auth/csrf`, frontend bootstrap | Must call `bootstrapAuth()` before first POST |
| Durable access revocation (Postgres) | Done | `revoked_access_jtis`, `access_revocation.py`, `deps.py` | Test env skips PG jti check for speed |
| Distributed rate limits | Done (when Redis URI set) | `limiter.py`, `SLOWAPI_STORAGE_URI`, `docs/rate-limiting-and-abuse-controls.md` | Empty URI = in-memory only |
| Parser replay CLI | Done | `opt-cli replay-payload`, `services/replay.py`, `docs/parser-replay-runbook.md` | No write/repair path (by design) |
| Provider drift auto-quarantine | Done | `schema_drift_failures`, `ingestion_sync.py`, Ops UI | Threshold tuning per environment |
| Correlation API → Celery → run row | Done | `jobs.py`, `tasks/ingestion.py`, `ingestion_runs.correlation_id`, `celery_tracing.py` | Beat-scheduled runs use `None` correlation |
| Single Beat contract + dedup | Documented + partial code | `docs/distributed-scheduling-model.md`, Redis dedup | No automatic multi-beat prevention |
| API contract tests | Done (opt-in) | `tests/contract/test_api_contract.py`, `RUN_CONTRACT_TESTS=1` | Requires live migrated stack + admin seed |
| Playwright approval lifecycle | Done (opt-in) | `e2e/auth-lifecycle.spec.ts`, Traefik ingress `:9567` | Flaky if admin queue has many rows |
| Canonical source transparency (gas) | Done | `canonical_selection_note`, `docs/canonical-sources.md` | Benchmarks multi-source merge not implemented |
| OpenTelemetry traces | Stub / future | `docs/observability-and-tracing.md` | Exporter not configured |
