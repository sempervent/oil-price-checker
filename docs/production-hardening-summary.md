# Production hardening — implementation summary

This document complements [`production-readiness-audit.md`](production-readiness-audit.md) (baseline risks) with **what was implemented** and what remains.

## Changed areas (file-level)

- **Backend auth & security:** `app/core/{config,security,password_policy,errors,redis_client,logging_config,limiter}.py`, `app/models/{user,refresh_token,provider}.py`, `app/services/auth_service.py`, `app/api/deps.py`, `app/api/v1/endpoints/auth.py`, `alembic/versions/20250329_production_hardening.py`
- **Resilience:** `app/services/ingestion_sync.py`, `app/tasks/ingestion.py`, `app/api/v1/endpoints/ops.py`, `app/api/v1/endpoints/jobs.py`, `app/core/config.py` (`AAA_INGESTION_ENABLED`, circuit settings)
- **Observability:** `app/main.py`, `app/middleware/{request_context,prometheus_http}.py`, `app/observability/metrics.py`, `app/api/v1/endpoints/health.py`
- **Frontend:** `src/composables/useApi.ts`, `src/stores/session.ts`, `src/components/StateChoropleth.vue`, `src/views/OpsView.vue`
- **Ops:** `ops/docker-compose.yml`, `backend/Dockerfile*`, `Makefile`, `ops/scripts/{backup,restore}.sh`, `.pre-commit-config.yaml`, `.env.example`
- **Docs:** `docs/{secrets-and-environments,backup-restore,data-retention,deployment-guide,release-checklist,parser-drift-playbook}.md`, `CHANGELOG.md`, this file
- **Tests:** `tests/conftest.py`, `tests/test_password_policy.py`, `tests/test_production_config.py`, updates to `test_security.py`, `test_config.py`

## Risks mitigated

| Risk | Mitigation |
|------|------------|
| Long-lived JWT without revocation | 15m access + refresh rotation + logout denylist (Redis) + refresh revocation in DB |
| Weak default secrets in prod | `ENVIRONMENT=production` validates `SECRET_KEY` length and blocks default admin password unless explicit flag |
| Credential stuffing | SlowAPI limits on login/signup/refresh; account lockout after N failures |
| Overlapping ingestion | Redis `SET NX` lock per provider |
| Runaway provider failures | DB circuit fields + cooldown |
| AAA legal/ops exposure | `AAA_INGESTION_ENABLED` + admin disable + rate limits on manual ingest |
| Blind operations | JSON logs + `X-Request-ID` + Prometheus metrics + richer health `components` |
| Container posture | Non-root `optapp` user in Python images; compose `restart` + named network |

## Residual known risks

- **SPA + Bearer tokens** remain XSS-sensitive; httpOnly cookie sessions would need CSRF design (not implemented).
- **JWT denylist** depends on Redis; loss of Redis does not revoke DB refresh tokens until they expire.
- **Celery Beat** must stay single-writer unless you add distributed locking.
- **AAA / OPEC HTML/XML** can still break between releases; mitigated by flags, circuit breaker, and playbooks—not eliminated.
- **Rate limiting** defaults to in-memory per process unless SlowAPI Redis backend is configured for multi-node API (document operational need).

## Commands to verify locally

```bash
cd backend && pip install -e ".[dev]" && alembic upgrade head && pytest
cd frontend && npm install && npm test && npm run lint
make verify   # from repo root, after installs
cd ops && docker compose up --build
curl -s localhost:8000/internal/metrics | head
curl -s localhost:8000/api/v1/health/ready
```

## One more week (prioritized)

1. **SlowAPI + Redis** storage for horizontal API replicas.
2. **httpx API contract tests** against Compose (auth lifecycle, refresh, logout denylist).
3. **Replay CLI:** `opt-cli replay-payload --id N` to re-run normalization from `raw_source_payloads`.
4. **OpenTelemetry** trace context propagation from `X-Request-ID` into Celery headers.
5. **E2E Playwright** full flow (signup → approve → dashboard) wired in CI with Compose service names.
