# Observability and tracing

## Request correlation

- Every HTTP request receives `X-Request-ID` (from client header or generated) via `RequestContextMiddleware`.
- Celery `ingest_provider` logs `correlation_id` from the API trigger and stores it on `ingestion_runs`.
- `app/celery_tracing.py` registers `task_prerun` logging for task name + `correlation_id`.

## Logging

- Structured JSON logs when `LOG_FORMAT=json`.
- **Do not** log refresh tokens, passwords, or raw API keys.

## Metrics

- Prometheus: `GET /internal/metrics` (keep off public ingress; not proxied by default frontend nginx).

## OpenTelemetry (optional next step)

Full OTel exporters are **not** wired by default. To add:

1. `opentelemetry-instrumentation-fastapi`, `celery`, `sqlalchemy`, `httpx`.
2. Export to OTLP collector sidecar.
3. Propagate trace context in Celery headers (`traceparent`).

Current codebase prioritizes **correlation IDs** and structured logs over full distributed traces.
