# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Security

- httpOnly refresh cookie + in-memory access JWT; CSRF double-submit for mutating API calls when enabled.
- Postgres `revoked_access_jtis` for durable access-token revocation (Redis denylist remains optional accelerator).
- Distributed SlowAPI rate limits when `SLOWAPI_STORAGE_URI` points to Redis.

### Security (earlier)

- Short-lived JWT access tokens with `jti`, Redis-backed logout denylist, refresh token rotation (DB).
- Argon2id for new password hashes (bcrypt verify retained for legacy).
- SlowAPI rate limits on auth and sensitive ops endpoints.
- Production config validation for weak secrets and default admin password.

### Added

- `opt-cli replay-payload list|parse`, stored `xml_text`/`html_text`/full EIA JSON for forensics.
- Ingestion `correlation_id` / `trigger_source`, Celery dedup key, parse-drift auto-quarantine.
- Contract tests (`RUN_CONTRACT_TESTS=1`) and Playwright approval lifecycle spec.
- Docs: session auth, rate limits, parser replay, scheduling model, observability, RC checklist, readiness matrix.

### Added (earlier)

- Circuit breaker fields on providers, Redis ingest lock, AAA feature flag.
- Prometheus metrics endpoint, structured JSON logging option, security headers.
- Backup/restore scripts, extended ops UI, vendored map fallback.
