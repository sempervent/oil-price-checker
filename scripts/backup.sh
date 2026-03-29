#!/usr/bin/env bash
exec "$(cd "$(dirname "$0")/.." && pwd)/ops/scripts/backup.sh" "$@"
