# Local ingress routing (Traefik + NGINX)

> **Internet warning:** This file describes **local dev** on port **9567**. That stack exposes Mailhog, Traefik dashboard, and metrics paths by design. For a **public VPS**, use **`ops/docker-compose.vps.yml`** and [`external-exposure-audit.md`](external-exposure-audit.md).

## Why this layout exists

| Layer | Responsibility |
|--------|----------------|
| **Traefik** (listens on **:9567**) | Edge router: path/host switching, `StripPrefix` for sub-path apps, optional metrics path rewrite. **Single published host port** for the dev stack. |
| **NGINX** (`frontend` service) | **Static Vue build + SPA fallback only.** It does **not** proxy `/api` or Mailhog — that would duplicate Traefik and create a “hall of mirrors” with conflicting headers and cookie paths. |
| **FastAPI** (`backend`) | JSON API, OpenAPI, `/internal/metrics`, versioned health under `/api/v1/health/*`, plus a duplicate liveness route at `/health/live` for probes. |
| **Mailhog** | SMTP sink + Web UI (path prefix is fragile for some assets; host alias recommended). |

## Endpoint map (primary: `localhost:9567`)

| Purpose | URL |
|--------|-----|
| App (Vue SPA) | `http://localhost:9567/` |
| API | `http://localhost:9567/api/v1/...` |
| OpenAPI docs | `http://localhost:9567/docs` |
| Metrics (alias) | `http://localhost:9567/metrics` → backend `/internal/metrics` |
| Mailhog UI (path) | `http://localhost:9567/mailhog/` |
| Traefik dashboard (path) | `http://localhost:9567/traefik/dashboard/` |
| SPA routes (`/ops`, `/dashboard`, …) | Same origin as app — `http://localhost:9567/ops` etc. |

Frontend uses `VITE_API_BASE=/api/v1` in the Docker image so the browser calls the **same origin** `/api/v1/...` (Traefik → backend). CSRF and cookies stay on `Host: localhost`, port **9567**.

## Host-based aliases (optional)

Add to `/etc/hosts` (or equivalent):

```text
127.0.0.1 app.localhost api.localhost mail.localhost traefik.localhost
```

| Host | Use |
|------|-----|
| `http://app.localhost:9567` | Same as main app entry (different cookie jar than `localhost` — see caveats). |
| `http://api.localhost:9567` | Entire host goes to FastAPI (handy for curl/OpenAPI). |
| `http://mail.localhost:9567` | Mailhog UI without path prefix (most reliable). |
| `http://traefik.localhost:9567/dashboard/` | Traefik dashboard without `StripPrefix`. |

## Traefik dashboard (dev-only)

- Enabled with `--api.dashboard=true` and **`--api.insecure=true`** in `ops/docker-compose.yml` (no auth). **Do not use this pattern on the public internet.**
- To harden: remove both flags, use TLS + Basic auth or IP allowlist via Traefik middlewares, and/or expose dashboard only on an admin VPN.

## Forwarded headers

Uvicorn runs with `--proxy-headers` and `UVICORN_FORWARDED_ALLOW_IPS` (default `*` in Compose dev) so `X-Forwarded-Proto` / `X-Forwarded-For` from Traefik are honored. Tighten in production to your edge CIDRs.

## Optional direct host ports

Default Compose **does not** publish Postgres, Redis, backend `8000`, or Mailhog `8025` to the host — only **9567**. For local tools (psql, redis-cli, hitting API without Traefik), merge:

```bash
docker compose -f docker-compose.yml -f docker-compose.override.ports.example.yml up --build
```

Or copy `ops/docker-compose.override.ports.example.yml` to `ops/docker-compose.override.yml` (gitignored).

## Debugging bad routing

1. **Traefik**: open `http://localhost:9567/traefik/dashboard/` → HTTP routers; confirm rule priority (API routes should beat `PathPrefix(/)` for the SPA).
2. **404 on `/api/...`**: check backend container labels and `traefik.docker.network=oil_tracker_net`.
3. **Blank Mailhog under `/mailhog`**: use `http://mail.localhost:9567` (absolute asset links).
4. **CORS errors**: ensure `CORS_ORIGINS` in Compose includes `http://localhost:9567` (and any host alias you use in the browser).
5. **CSRF 403**: must use **one** browser origin consistently (e.g. always `localhost:9567`, not mixing `127.0.0.1` and `localhost`).

## Verification

```bash
make ingress-smoke
# or
bash ops/scripts/ingress-smoke.sh
```

Requires stack: `cd ops && docker compose up --build`.
