#!/usr/bin/env bash
# Logical backup of oil_tracker (Postgres). Requires pg_dump and network to DB.
# Usage: POSTGRES_HOST=localhost POSTGRES_USER=opt POSTGRES_DB=oil_tracker ./ops/scripts/backup.sh ./backups/opt-$(date +%Y%m%d).dump

set -euo pipefail
OUT="${1:?output path required}"
HOST="${POSTGRES_HOST:-localhost}"
PORT="${POSTGRES_PORT:-5432}"
USER="${POSTGRES_USER:-opt}"
DB="${POSTGRES_DB:-oil_tracker}"
export PGPASSWORD="${POSTGRES_PASSWORD:-opt}"

mkdir -p "$(dirname "$OUT")"
pg_dump -h "$HOST" -p "$PORT" -U "$USER" -Fc -f "$OUT" "$DB"
echo "Wrote $OUT"
