#!/usr/bin/env bash
# Run API contract tests against a running backend (see tests/contract).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
export RUN_CONTRACT_TESTS="${RUN_CONTRACT_TESTS:-1}"
export API_CONTRACT_BASE_URL="${API_CONTRACT_BASE_URL:-http://127.0.0.1:8000}"
cd "${ROOT}/backend"
exec pytest tests/contract -v -m contract
