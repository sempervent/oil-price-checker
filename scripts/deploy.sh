#!/usr/bin/env bash
# Idempotent deploy: build images, run migrations via container entrypoint, restart stack.
# Usage:
#   ENV_FILE=.env.production ./scripts/deploy.sh
#   COMPOSE_FILE=ops/docker-compose.vps.yml PULL=1 ./scripts/deploy.sh
#
# Rollback: pin image digests/tags in compose and re-run; restore DB from backup if needed (docs/backup-restore.md).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ENV_FILE="${ENV_FILE:-${ROOT}/.env.production}"
COMPOSE="${COMPOSE_FILE:-${ROOT}/ops/docker-compose.vps.yml}"
PULL="${PULL:-0}"

if [[ ! -f "${ENV_FILE}" ]]; then
  echo "Missing ${ENV_FILE}. Copy from .env.production.example and fill secrets." >&2
  exit 1
fi

cd "${ROOT}"

if [[ "${PULL}" == "1" ]] && [[ -d "${ROOT}/.git" ]]; then
  echo ">>> git pull"
  git pull --ff-only
fi

echo ">>> docker compose build (${COMPOSE})"
docker compose -f "${COMPOSE}" --env-file "${ENV_FILE}" build --pull

echo ">>> docker compose up -d"
docker compose -f "${COMPOSE}" --env-file "${ENV_FILE}" up -d

echo ">>> done"
if [[ "${COMPOSE}" == *"docker-compose.vps.yml"* ]]; then
  echo "HTTPS: use PUBLIC_HOST from ${ENV_FILE} (e.g. curl -fsS https://YOUR_HOST/healthz after DNS + certs)."
else
  echo "Nginx prod compose: smoke with curl -k https://localhost/api/v1/health/live (or your vhost)."
fi
