#!/bin/sh
set -eu

# Fail fast in production-like environments (Compose prod profile / real deploy).
if [ "${ENVIRONMENT:-}" = "production" ]; then
  if [ -z "${SECRET_KEY:-}" ] || [ "${#SECRET_KEY}" -lt 32 ]; then
    echo "FATAL: SECRET_KEY must be set and at least 32 characters when ENVIRONMENT=production" >&2
    exit 1
  fi
  if [ "${ALLOW_INSECURE_SEED_CREDENTIALS:-false}" = "true" ]; then
    echo "FATAL: ALLOW_INSECURE_SEED_CREDENTIALS must not be true in production" >&2
    exit 1
  fi
fi

echo "Running alembic upgrade head..."
alembic upgrade head

if [ "${OPT_BOOTSTRAP_ON_START:-true}" = "true" ]; then
  echo "Running opt-cli bootstrap (idempotent)..."
  opt-cli bootstrap || true
fi

exec "$@"
