# oil-price-tracker

Near-production monorepo for **global crude benchmarks** (WTI, Brent, OPEC Reference Basket) and **U.S. state-level gasoline** prices with historical storage, scheduled ingestion, analytics, mapping, and alerting.

## Repository layout

```
backend/          FastAPI + SQLAlchemy 2 + Alembic + Celery workers
frontend/       Vue 3 + Vite + TypeScript + Pinia + D3 + TopoJSON/US Atlas
ops/            Docker Compose stack (Traefik :9567, PostGIS, Redis, Celery, Mailhog)
docs/           Architecture, data model, providers, ADRs, runbook
```

## Internet-facing (single VPS)

Use **`ops/docker-compose.vps.yml`** with Let’s Encrypt, strict routing, and no Mailhog/dashboard/metrics on the public listener. See [`docs/vps-deployment.md`](docs/vps-deployment.md) and [`docs/external-exposure-audit.md`](docs/external-exposure-audit.md). Deploy: `./scripts/deploy.sh` (expects `.env.production`).

**Dev Traefik (`:9567`) must not be placed on the public internet** without redesign — it exposes the dashboard, Mailhog, and metrics paths by design.

## Quick start (Docker)

```bash
cd ops
docker compose up --build
```

- **Single entry (Traefik):** http://localhost:9567/ — Vue app, `/api/v1/...`, `/docs`, Mailhog under `/mailhog/`, Traefik dashboard under `/traefik/dashboard/`  
- **Details / host aliases:** [`docs/local-ingress-routing.md`](docs/local-ingress-routing.md)  
- **Optional direct ports** (psql, Mailhog :8025, API :8000): merge `docker-compose.override.ports.example.yml` (see doc above)  
- **Seeded admin:** `SEED_ADMIN_EMAIL` / `SEED_ADMIN_PASSWORD` (see `.env.example`)

The backend container runs `alembic upgrade head`, `opt-cli bootstrap` (providers, grades, states, admin, demo prices), then Uvicorn (with `--proxy-headers` for Traefik). Celery worker/beat start after the API passes `/api/v1/health/live`.

### EIA live data

Set `EIA_API_KEY` in your environment (or root `.env` consumed by Compose) to enable official EIA pulls. Without it, EIA fetches are skipped and **demo seed prices** still power the dashboard.

## Local dev (without Docker UI)

1. Start PostGIS + Redis (or use Compose for only `postgres` + `redis`).  
2. Backend:

```bash
cd backend
python3.12 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp ../.env.example ../.env   # optional
alembic upgrade head
opt-cli bootstrap
uvicorn app.main:app --reload --port 8000
```

3. Frontend:

```bash
cd frontend
npm install
npm run dev
```

Vite proxies `/api` and `/health` to `localhost:8000`. For full-stack browser testing against Compose, use **http://localhost:9567** (Traefik) so cookies/CSRF match production-like same-origin behavior.

## Tests and verification

```bash
make verify          # ruff, mypy, pytest, eslint, vitest (requires dev deps installed)
make verify-rc       # verify + instructions for contract + Playwright against Compose
make contract-test   # requires backend up: RUN_CONTRACT_TESTS=1 pytest tests/contract
bash ops/scripts/smoke.sh http://127.0.0.1:8000
make ingress-smoke   # with Compose up: Traefik :9567 (see ops/scripts/ingress-smoke.sh)
cd backend && pytest && ruff check app tests && mypy app
cd frontend && npm test && npm run lint
```

Playwright: `cd frontend && npx playwright test` with the stack reachable at **http://localhost:9567** by default (`frontend/playwright.config.ts`). Override with `PLAYWRIGHT_BASE_URL` if using legacy published ports.

API contract tests: `RUN_CONTRACT_TESTS=1 API_CONTRACT_BASE_URL=http://127.0.0.1:9567 pytest backend/tests/contract -v` (Traefik ingress) or `...8000` if you publish backend directly (`docker-compose.override.ports.example.yml`).

## Security (summary)

- **Auth:** Short-lived JWT in memory + httpOnly refresh cookie (non-test) + CSRF on mutations; refresh rotation (DB); Postgres `revoked_access_jtis` + optional Redis jti denylist on logout; Argon2id password hashes.
- **Hardening:** Redis-backed SlowAPI when `SLOWAPI_STORAGE_URI` is set, production env validation, security headers, optional JSON logs, Prometheus metrics at `GET /internal/metrics` (keep off public URLs).
- **Details:** [`docs/session-auth-architecture.md`](docs/session-auth-architecture.md), [`docs/production-readiness-audit.md`](docs/production-readiness-audit.md), [`docs/secrets-and-environments.md`](docs/secrets-and-environments.md), [`docs/release-readiness-matrix.md`](docs/release-readiness-matrix.md).

## Map asset (offline)

```bash
make vendor-map   # downloads TopoJSON to frontend/public/data/states-10m.json
```

## Documentation

- [Architecture](docs/architecture.md)  
- [Data model](docs/data-model.md)  
- [Providers & compliance](docs/providers.md)  
- [Operations runbook](docs/runbook.md)  
- [Local ingress (Traefik :9567)](docs/local-ingress-routing.md)  
- [External exposure audit](docs/external-exposure-audit.md) · [VPS + TLS](docs/vps-deployment.md) · [Public readiness](docs/internet-exposure-readiness.md)  
- [API examples](docs/api-examples.md)  
- [ADRs](docs/adr/)

## Security notes

- Change `SECRET_KEY` and admin password for any shared or production deployment.  
- JWT auth; pending/rejected users cannot obtain a token (login is blocked until approval).  
- AAA ingestion is **fallback/supplemental** and isolated; review robots/TOS before scaling traffic.

## License

See repository `LICENSE`.
