#!/usr/bin/env bash
# Smoke Traefik entrypoint (:9567) — app, API, Mailhog path, Traefik dashboard path.
set -euo pipefail
BASE="${INGRESS_BASE_URL:-http://127.0.0.1:9567}"

echo "ingress smoke: BASE=${BASE}"

curl -fsS "${BASE}/" | grep -qiE '<html|DOCTYPE' || {
  echo "FAIL: frontend root" >&2
  exit 1
}

curl -fsS "${BASE}/api/v1/health/live" | grep -q ok || {
  echo "FAIL: API health" >&2
  exit 1
}

curl -fsSL -o /dev/null "${BASE}/mailhog/" || {
  echo "FAIL: Mailhog UI (path)" >&2
  exit 1
}

curl -fsSL -o /dev/null "${BASE}/traefik/dashboard/" || {
  echo "FAIL: Traefik dashboard (path)" >&2
  exit 1
}

echo "ingress smoke ok"
