#!/usr/bin/env bash
# Quick HTTP smoke against API root (default http://127.0.0.1:8000).
set -euo pipefail
BASE="${1:-http://127.0.0.1:8000}"
curl -fsS "${BASE}/api/v1/health/live" | grep -q ok || curl -fsS "${BASE}/api/v1/health/live"
echo "smoke ok: ${BASE}/api/v1/health/live"
