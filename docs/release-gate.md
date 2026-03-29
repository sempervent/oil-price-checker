# Release gate (PASS / FAIL)

This is a **hard barrier** before calling the system production-ready. Each row is PASS only with cited evidence (test, doc, script, or code path).

| # | Criterion | PASS | Evidence |
|---|-----------|------|----------|
| 1 | Auth/session: httpOnly refresh, CSRF on mutating requests, access token in memory only | ☐ | Code: `backend/app/api/v1/endpoints/auth.py`, middleware CSRF; frontend `frontend/src/composables/useApi.ts`, `frontend/src/stores/session.ts`; doc: `docs/session-auth-architecture.md` |
| 2 | Revocation durable (Postgres) + Redis accelerator documented behavior on Redis loss | ☐ | Code: revocation store + token checks; doc: `docs/deployment-reality-audit.md` § Redis outage; `docs/rate-limiting-and-abuse-controls.md` |
| 3 | Rate limits distributed (Redis-backed SlowAPI) | ☐ | Code: `backend/app/core/limiter.py`, config `REDIS_URL`; doc: `docs/rate-limiting-and-abuse-controls.md` |
| 4 | Replay CLI parses real payloads without writing bad rows by default | ☐ | Code: `backend/app/cli/replay_payload.py`, `backend/tests/test_replay_parse.py`; doc: `docs/parser-replay-runbook.md` |
| 5 | Drift / quarantine path proven (metrics + provider state) | ☐ | Code: `backend/app/services/ingestion_sync.py` (quarantine), `backend/app/observability/metrics.py` (`QUARANTINE_EVENTS`); doc: `docs/parser-drift-playbook.md` |
| 6 | Contract tests | ☐ | Run: `make contract-test` → `backend/tests/contract/test_api_contract.py` |
| 7 | E2E (Playwright) | ☐ | Run: `cd frontend && npx playwright test` (requires API + UI up) |
| 8 | Chaos drills executed (Redis flush, Postgres restart, worker restart) and logs reviewed | ☐ | Script: `scripts/chaos_test.sh`; doc: `docs/chaos-testing.md` |
| 9 | Backup + restore verified on a disposable DB clone | ☐ | Scripts: `scripts/backup.sh`, `scripts/restore.sh` → `ops/scripts/backup.sh`, `ops/scripts/restore.sh`; doc: `docs/backup-restore.md` |
| 10 | Deployment outside dev laptop (prod compose or k8s) with TLS edge | ☐ | `ops/docker-compose.prod.yml`, `deploy/nginx/nginx.prod.conf`, `deploy/nginx/README.md`, `scripts/deploy.sh`; doc: `docs/deployment-profiles.md` |
| 11 | Data quality findings visible to admins (API + Ops UI) | ☐ | API: `backend/app/api/v1/endpoints/ops.py` (`/ops/data-quality/*`); UI: `frontend/src/views/OpsView.vue` |
| 12 | Alert deduplication (time window per rule + key) | ☐ | Code: `backend/app/services/alert_emit.py`; tests: `backend/tests/test_alert_emit.py`; tasks: `backend/app/tasks/alerts.py` |
| 13 | Internet edge: no `/internal`, `/metrics`, Mailhog, or Traefik UI on public listener; TLS + strict `Host` | ☐ | `ops/docker-compose.vps.yml`, `deploy/traefik/dynamic-vps/`; audit: `docs/external-exposure-audit.md`; readiness: `docs/internet-exposure-readiness.md` |

## Sign-off

- **Engineer:** _________________ **Date:** _________
- **All items PASS:** ☐ Yes ☐ No — if No, list blockers below.

**Blockers / notes:**

