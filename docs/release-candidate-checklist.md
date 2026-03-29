# Release candidate checklist

Use before tagging a release candidate or production deploy.

## Security & auth

- [ ] `ENVIRONMENT=production` with strong `SECRET_KEY` and non-default `SEED_ADMIN_PASSWORD` (or explicit escape hatch documented).
- [ ] `AUTH_COOKIE_SECURE=true` behind TLS.
- [ ] CORS origins restricted to real frontends.
- [ ] `SLOWAPI_STORAGE_URI` points to Redis in multi-instance API deployments.
- [ ] `RATE_LIMIT_BYPASS_*` unset in production.

## Data & migrations

- [ ] `alembic upgrade head` applied; `READINESS_CHECK_MIGRATIONS` enabled where appropriate.
- [ ] Backup taken (`ops/scripts/backup.sh`); restore drill documented.

## Runtime

- [ ] Single **Celery Beat** replica (see `docs/distributed-scheduling-model.md`).
- [ ] Redis reachable for broker, results, optional rate limits, locks, dedup.
- [ ] Postgres + PostGIS healthy.

## Verification commands

```bash
make verify
RUN_CONTRACT_TESTS=1 API_CONTRACT_BASE_URL=http://127.0.0.1:9567 pytest backend/tests/contract -v
cd frontend && npm run test && npx playwright test
```

## Smoke

```bash
make ingress-smoke   # Traefik :9567; or ./ops/scripts/smoke.sh http://127.0.0.1:8000 with override ports
```

## Docs

- [ ] `docs/release-readiness-matrix.md` updated for this release.
- [ ] Known limitations section in README or CHANGELOG reviewed.
