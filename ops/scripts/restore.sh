#!/usr/bin/env bash
# Restore from pg_dump custom-format backup. **Overwrites target database objects.**
# Usage: ./ops/scripts/restore.sh ./backups/opt-20250329.dump

set -euo pipefail
DUMP="${1:?dump file required}"
HOST="${POSTGRES_HOST:-localhost}"
PORT="${POSTGRES_PORT:-5432}"
USER="${POSTGRES_USER:-opt}"
DB="${POSTGRES_DB:-oil_tracker}"
export PGPASSWORD="${POSTGRES_PASSWORD:-opt}"

pg_restore --clean --if-exists -h "$HOST" -p "$PORT" -U "$USER" -d "$DB" "$DUMP"
echo "Restore completed into $DB"
