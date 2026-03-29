# Operator dashboards (what to watch)

If you do not run Grafana yet, treat this as a **checklist** against logs and `/internal/metrics` (scrape from an internal network; blocked at the public nginx edge in `deploy/nginx/nginx.prod.conf`).

## Healthy signals

- **`http_requests_total`** — Steady low 5xx rate relative to traffic.
- **`ingestion_wall_seconds` histogram** — No persistent shift upward per provider after upstream changes.
- **`quarantine_events` / drift-related counters** — Zero or rare; spikes correlate with known provider changes.
- **`alert_events_created` vs `alert_events_suppressed{reason="dedup_window"}`** — Suppressed should dominate repeat conditions; created should not grow unbounded without triage.
- **`data_quality_findings` counter** — Occasional bumps OK; sustained growth means investigate sources before trusting charts.

## Bad signals

- **Rising `auth_failures` by type** — Possible credential stuffing or broken client refresh loop.
- **Circuit-open providers** (Ops UI) with **no** corresponding incident comms from the vendor.
- **Postgres connection errors** in API logs while CPU is low — pool exhaustion or network partition.
- **Redis errors** adjacent to **429 storms** or **auth anomalies** — limiter or session accelerator degraded.

## Trace / correlation

- Request header `X-Request-ID` (or generated id) should appear in API logs; Celery tasks should log the same `correlation_id` when passed from HTTP handlers.
- For full OTLP export, extend `docs/observability-and-tracing.md` when implemented.

## On-call quick path

1. Health: `GET /api/v1/health/live` and readiness (if exposed internally).
2. Ops UI: providers + ingestion history + data quality findings.
3. Metrics scrape + last 30m of structured logs for the same `correlation_id`.
