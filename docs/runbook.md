# Operational runbook

## Health endpoints

| Endpoint | Auth | Intent |
| --- | --- | --- |
| `GET /healthz` | Public | Minimal liveness (no dependency checks) — preferred for internet probes. |
| `GET /health/live` | Public | Process up (k8s liveness). |
| `GET /api/v1/health/live` | Public | Same, versioned path. |
| `GET /api/v1/health/ready` | Public | DB + Redis connectivity. |
| `GET /api/v1/health/full` | Authenticated | Celery ping + provider snapshot. |

## Scheduled jobs (Celery beat)

- `ingest_provider(eia|opec|aaa)` on staggered cron schedules.  
- `evaluate_alert_rules` hourly.  
- `record_source_health` hourly.

Tune schedules in `app/celery_app.py`.

## Manual operations

```bash
# Inside backend container or venv
opt-cli backfill --provider eia
opt-cli bootstrap          # idempotent seeds
```

Admin API:

- `POST /api/v1/jobs/ingestion/trigger?provider_code=eia`  
- `POST /api/v1/ops/providers/eia/refetch`  
- `POST /api/v1/ops/alerts/evaluate-now`

## SMTP

Development uses **Mailhog** behind Traefik: **http://localhost:9567/mailhog/** or **http://mail.localhost:9567** (see [`local-ingress-routing.md`](local-ingress-routing.md)). Backend sends to `mailhog:1025` on the Docker network. Wire real SMTP by setting `SMTP_HOST`, `SMTP_PORT`, and implementing the send path where `signup` notes a hook in `app/api/v1/endpoints/auth.py`.

## Backup / restore

Standard PostgreSQL tooling (`pg_dump`, `pg_restore`) against the `oil_tracker` database. Include `raw_source_payloads` if audit replay is required (can be large).

## Failure modes

| Symptom | Checks |
| --- | --- |
| Empty dashboard | `EIA_API_KEY` missing? Demo seed ran? `ingestion_runs` errors? |
| AAA empty | Parser drift; inspect `raw_source_payloads` + HTML sample fixtures. |
| Alerts noisy | Narrow windows / thresholds; disable rules via `/api/v1/alerts/rules`. |
| Celery backlog | Worker logs, Redis memory, DB connection saturation. |
