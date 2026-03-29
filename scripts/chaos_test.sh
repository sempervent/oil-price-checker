#!/usr/bin/env bash
# Manual chaos / failure drills against a running Compose stack (dev file by default).
# NOT for production without approval. Expect brief disruption.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
COMPOSE="${COMPOSE_FILE:-${ROOT}/ops/docker-compose.yml}"

echo "=== Chaos: Redis flush (rate limits + dedup + locks reset) ==="
docker compose -f "${COMPOSE}" exec -T redis redis-cli FLUSHALL || true
echo "Done. API may error if SlowAPI cannot reconnect; restart backend if stuck."

echo "=== Chaos: restart Postgres (in-flight txns abort) ==="
docker compose -f "${COMPOSE}" restart postgres
sleep 8
docker compose -f "${COMPOSE}" exec -T postgres pg_isready -U opt -d oil_tracker

echo "=== Chaos: restart Celery worker mid-flight ==="
docker compose -f "${COMPOSE}" restart celery-worker

echo "=== Verify API live (Traefik :9567, else direct :8000 if override ports) ==="
API_URL="${API_SMOKE_URL:-http://127.0.0.1:9567}"
curl -fsS "${API_URL}/api/v1/health/live" || curl -fsS "http://127.0.0.1:8000/api/v1/health/live"

echo ""
echo "Chaos script finished. Check logs: docker compose -f ${COMPOSE} logs --tail=100 backend celery-worker"
echo "Expected: failed ingestion runs may exist; idempotent retries recover; no duplicate PK rows."
