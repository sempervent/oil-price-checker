#!/usr/bin/env bash
# Accelerated ingestion exercise (repeat backfills). Requires DB + opt-cli from host or exec.
# Usage: ./scripts/load_simulation.sh [iterations]
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
N="${1:-5}"

echo "Running ${N} sequential backfill rounds (eia,opec,aaa) via docker exec if compose up..."
COMPOSE="${COMPOSE_FILE:-${ROOT}/ops/docker-compose.yml}"

if docker compose -f "${COMPOSE}" ps backend 2>/dev/null | grep -q running; then
  for i in $(seq 1 "${N}"); do
    echo "--- Round ${i} ---"
    docker compose -f "${COMPOSE}" exec -T backend opt-cli backfill --provider eia || true
    docker compose -f "${COMPOSE}" exec -T backend opt-cli backfill --provider opec || true
    docker compose -f "${COMPOSE}" exec -T backend opt-cli backfill --provider aaa || true
  done
else
  echo "Compose backend not running; run from backend venv:"
  cd "${ROOT}/backend"
  for i in $(seq 1 "${N}"); do
    opt-cli backfill --provider eia || true
    opt-cli backfill --provider opec || true
    opt-cli backfill --provider aaa || true
  done
fi

echo "Done. Verify: SELECT count(*) FROM oil_benchmark_observations; duplicate guard is ON CONFLICT DO NOTHING."
