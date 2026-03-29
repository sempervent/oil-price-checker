# Architecture overview

## Components

- **FastAPI** exposes versioned JSON under `/api/v1`, with JWT authentication and role-based admin routes.
- **PostgreSQL 16 + PostGIS** stores normalized time-series (`oil_benchmark_observations`, `state_fuel_prices`), dimension tables (`states`, `fuel_grades`, `source_providers`), operational tables (`ingestion_runs`, `raw_source_payloads`), alerting, and audit history.
- **Redis** backs Celery broker/result backend and supports lightweight readiness checks.
- **Celery worker + beat** run scheduled ingestion (per-source cadence), source health snapshots, and alert evaluation.
- **Vue 3 SPA** uses Pinia for session/dashboard state, Vue Router for navigation, and **D3** (+ **TopoJSON / us-atlas**) for choropleth and line charts. In local Docker, **Traefik** routes `/` to **NGINX** (static SPA only) and `/api` to FastAPI — see [`local-ingress-routing.md`](local-ingress-routing.md).

## Layering

1. **Providers** (`app/providers/*`) implement a small adapter contract and return normalized `BenchmarkPoint` / `StateFuelPoint` structures plus raw payload blobs for audit.
2. **Ingestion** (`app/services/ingestion_sync.py`, Celery tasks) persists rows idempotently using PostgreSQL `ON CONFLICT DO NOTHING` on natural keys.
3. **Read helpers** (`app/services/query_helpers.py`) encapsulate dashboard/trend queries (latest benchmark, best-source-per-state selection, movers).
4. **HTTP routers** (`app/api/v1/endpoints/*`) stay thin and call services / queries directly.

## Data flow

```mermaid
flowchart LR
  subgraph sources
    EIA[EIA API]
    OPEC[OPEC basket]
    AAA[AAA pages]
  end
  subgraph workers
    CW[Celery worker]
    CB[Celery beat]
  end
  subgraph data
    PG[(Postgres/PostGIS)]
    RD[(Redis)]
  end
  subgraph app
    API[FastAPI]
    UI[Vue SPA]
  end
  CB --> CW
  CW --> EIA & OPEC & AAA
  CW --> PG
  API --> PG
  UI --> API
  CW --> RD
```

## Non-goals (current iteration)

- Multi-tenant billing, SMS/push delivery for alerts (events are stored and visible in UI/API).  
- Sub-state (metro/county) fuel pricing.  
- Guaranteed 24/7 correctness of AAA HTML scraping (explicitly treated as brittle fallback).
