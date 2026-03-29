# External exposure audit (Phase 0)

This document classifies what the **local dev Traefik** stack (`ops/docker-compose.yml`, port **9567**) exposes today, what must **never** be internet-public without controls, and what happens if you bind `0.0.0.0` without hardening.

## 1. Endpoints currently exposed via Traefik (dev)

| Path / route | Target | Purpose |
|--------------|--------|---------|
| `/` | NGINX (Vue static) | SPA |
| `/api`, `/api/v1/*` | FastAPI | JSON API (auth, data, jobs, ops for admins) |
| `/internal/metrics` (via `GET /metrics` rewrite) | FastAPI | Prometheus text exposition |
| `/internal/*` (direct) | FastAPI | Metrics (same app) |
| `/health/*`, `/health/live` | FastAPI | Liveness |
| `/docs`, `/redoc`, `/openapi.json` | FastAPI | OpenAPI UI + schema |
| `/mailhog`, `mail.localhost` | Mailhog | SMTP sink UI |
| `/traefik/*`, `traefik.localhost` | Traefik `api@internal` | Dashboard + raw API |

Host rules also send **`api.localhost`** entirely to the backend (all paths).

## 2. MUST NOT be public (without additional controls)

| Surface | Why |
|---------|-----|
| **`/internal/*` including Prometheus** | Unauthenticated metrics leak topology, traffic shape, and operational labels; enables targeted attacks. |
| **`GET /metrics` → `/internal/metrics`** | Same as above. |
| **Traefik dashboard / raw API** | Full routing graph, middlewares, potential misconfig surface; often equivalent to infra admin. |
| **Mailhog** | Arbitrary “email” capture, SSRF helper, debug UI. **Never** on a public IP. |
| **OpenAPI `/docs`, `/redoc`, `/openapi.json`** | Attackers enumerate endpoints, parameters, and auth flows. Disable on public internet by default (`EXPOSE_OPENAPI=false`). |
| **`/api/v1/health/full`** | Authenticated but if mis-routed without auth still risky — contains Celery/provider snapshot (treat as sensitive). |
| **Admin/ops API** (`/api/v1/ops/*`, jobs triggers) | Powerful; must require strong auth + rate limits + monitoring (not removed from public API by default, but must be **authenticated**). |

## 3. If bound to `0.0.0.0` today (dev compose “as-is” on the internet)

- **Credential stuffing** against `/api/v1/auth/login` (rate limits help but are not a WAF).
- **Metrics scraping** → capacity planning for abuse, possible correlation with releases.
- **Traefik dashboard** (`--api.insecure=true`) → catastrophic if reachable: attacker maps internals.
- **Mailhog** → trivial mail interception and phishing rehearsal surface.
- **Signup spam** and **refresh churn** unless limits and CAPTCHA/WAF exist.
- **DoS** via large bodies, slowloris-class patterns — mitigated partially by Traefik buffering/timeouts and app limits when configured.

## 4. Top 10 attack surfaces

1. **Traefik dashboard + insecure API** (dev defaults).  
2. **Mailhog** exposed.  
3. **Prometheus `/internal/metrics` or `/metrics` alias** exposed.  
4. **OpenAPI enumeration** (`/docs`, `/openapi.json`).  
5. **Auth endpoints** (login, signup, refresh) — brute force, credential stuffing, token replay.  
6. **CSRF** on cookie-backed mutations — mitigated by double-submit cookie + `SameSite`; must keep **HTTPS + `Secure` cookies** on public sites.  
7. **Session fixation / token theft** — XSS on SPA is out of scope here but CSP on static assets matters.  
8. **Admin routes** with stolen admin JWT.  
9. **Ingestion triggers** (rate-limited) — abuse cost and upstream provider ToS risk.  
10. **Dependency / supply chain** — keep images pinned and rebuild often.

**Replay CLI**: implemented as **`opt-cli`** only (`backend/app/cli.py`). **No HTTP route** exposes replay; risk is **shell/SSH access** to a host with DB credentials, not the public API.

## 5. Public vs private classification (required posture)

| Class | Endpoints | Protection level |
|-------|-----------|------------------|
| **Public** | `/`, static assets, `/api/v1/*` (application authz per route), minimal health (`/healthz`, `/api/v1/health/live`) | TLS, strict CORS, `Secure` cookies, SlowAPI + optional Traefik rate limit, request size limits, timeouts. |
| **Public (discouraged)** | `/api/v1/health/ready` | Often used behind LB; may reveal component status — acceptable for many teams; restrict if paranoid. |
| **Must stay private** | `/internal/*`, `/metrics` alias, Mailhog, Traefik dashboard, OpenAPI (default off in prod) | **Not routed** on public listeners; scrape metrics from internal network or SSH tunnel; use **ops/docker-compose.vps.yml** pattern. |

## 6. Enforcement (implemented)

- **`ops/docker-compose.vps.yml`**: Traefik **public** routers only for `Host(PUBLIC_HOST)` + `PathPrefix(/api)` + `Path(/healthz)` + `Path(/health/live)` — **no** `/internal`, **no** `/metrics`, **no** Mailhog, **no** dashboard by default.  
- **`EXPOSE_OPENAPI`**: disables `/docs`, `/redoc`, `/openapi.json` in FastAPI when false.  
- **`deploy/traefik/dynamic-vps/`**: buffering + global rate limit middleware (defense in depth).  
- **`deploy/nginx/nginx.prod.conf`**: denies `/internal/`, optional static hardening; TLS stack unchanged for nginx-based prod.  
- **Stricter SlowAPI** on login/signup/refresh in `auth.py`.

See also: [`public-exposure-boundaries.md`](public-exposure-boundaries.md), [`vps-deployment.md`](vps-deployment.md).
