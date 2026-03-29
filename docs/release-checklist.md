# Release checklist

## Preflight

- [ ] `make verify` (or CI equivalent) green
- [ ] `alembic upgrade head` on staging
- [ ] Smoke: login, dashboard, manual ingest, alert create
- [ ] Prometheus scrape of `/internal/metrics` from expected network only
- [ ] Secrets rotated if policy requires

## Rollout

- [ ] Database migration (if any) before app pods
- [ ] Deploy API + workers with matching image tag
- [ ] Deploy frontend assets
- [ ] Confirm Celery beat singleton

## Post-release

- [ ] Error rate dashboards
- [ ] Ingestion success by provider
- [ ] Redis memory / eviction

## Rollback

- [ ] Revert application image tags
- [ ] **Do not** downgrade DB schema without a reverse migration — prefer forward fix

## Changelog

Maintain `CHANGELOG.md` with [Keep a Changelog](https://keepachangelog.com/) sections for Added/Changed/Fixed/Security.
