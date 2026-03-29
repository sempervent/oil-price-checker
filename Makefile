.PHONY: verify verify-rc backend-lint backend-typecheck backend-test frontend-lint frontend-test \
	migrate vendor-map backup-restore-help contract-test smoke ingress-smoke deploy chaos simulate backup restore release-check

verify: backend-lint backend-typecheck backend-test frontend-lint frontend-test
	@echo "verify complete"

verify-rc: verify
	@echo "verify-rc: unit/lint done. With Compose up (Traefik :9567): make ingress-smoke && make contract-test && cd frontend && npx playwright test"

release-check: verify
	@echo "release-check: see docs/release-gate.md for PASS/FAIL evidence (contract/e2e/chaos/backup require running services)."

contract-test:
	cd backend && RUN_CONTRACT_TESTS=1 pytest tests/contract -v -m contract

smoke:
	bash ops/scripts/smoke.sh http://127.0.0.1:8000

ingress-smoke:
	bash ops/scripts/ingress-smoke.sh

deploy:
	bash scripts/deploy.sh

chaos:
	bash scripts/chaos_test.sh

simulate:
	bash scripts/load_simulation.sh

backup:
	bash scripts/backup.sh

restore:
	bash scripts/restore.sh

backend-lint:
	cd backend && ruff check app tests

backend-typecheck:
	cd backend && mypy app

backend-test:
	cd backend && pytest -q

frontend-lint:
	cd frontend && npm run lint

frontend-test:
	cd frontend && npm test

migrate:
	cd backend && alembic upgrade head

vendor-map:
	mkdir -p frontend/public/data
	curl -fsSL -o frontend/public/data/states-10m.json \
		"https://cdn.jsdelivr.net/npm/us-atlas@3.0.1/states-10m.json"

backup-restore-help:
	@echo "See ops/scripts/backup.sh and docs/backup-restore.md"
