from __future__ import annotations

from prometheus_client import Counter, Histogram, generate_latest

REQUESTS_TOTAL = Counter(
    "opt_http_requests_total",
    "HTTP requests",
    ["method", "path_group", "status"],
)
REQUEST_LATENCY = Histogram(
    "opt_http_request_duration_seconds",
    "HTTP request latency",
    ["method", "path_group"],
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10),
)
AUTH_FAILURES = Counter("opt_auth_failures_total", "Auth failures", ["reason"])
INGESTION_OUTCOMES = Counter(
    "opt_ingestion_outcomes_total",
    "Ingestion task outcomes",
    ["provider", "outcome"],
)
INGESTION_WALL_SECONDS = Histogram(
    "opt_ingestion_wall_seconds",
    "Wall time for ingest_provider task (Celery worker)",
    ["provider"],
    buckets=(1, 5, 10, 30, 60, 120, 300, 600, 1800),
)
ALERT_EVENTS_CREATED = Counter(
    "opt_alert_events_created_total",
    "Alert events emitted",
    ["severity"],
)
ALERT_EVENTS_SUPPRESSED = Counter(
    "opt_alert_events_suppressed_total",
    "Alert events not emitted (dedup etc.)",
    ["reason"],
)
DATA_QUALITY_FINDINGS = Counter(
    "opt_data_quality_findings_total",
    "Data quality findings recorded",
    ["finding_type", "severity"],
)
REPLAY_PAYLOAD_RUNS = Counter(
    "opt_replay_payload_runs_total",
    "CLI replay-payload parse invocations",
    ["outcome"],
)
QUARANTINE_EVENTS = Counter(
    "opt_provider_quarantine_events_total",
    "Provider auto-quarantine activations",
    ["provider"],
)


def metrics_payload() -> tuple[bytes, str]:
    return generate_latest(), "text/plain; version=0.0.4; charset=utf-8"


def path_group(path: str) -> str:
    if path.startswith("/api/v1/auth"):
        return "/api/v1/auth/*"
    if path.startswith("/api/v1/jobs") or path.startswith("/api/v1/ops"):
        return "/api/v1/ops/*"
    if path.startswith("/api/v1"):
        return "/api/v1/*"
    return path.rstrip("/") or "/"
