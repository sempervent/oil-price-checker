# Deployment profiles (dev / staging-like / production)

## Environment matrix

| Aspect | **dev** (`ops/docker-compose.yml`) | **staging-like** | **production nginx** (`ops/docker-compose.prod.yml`) | **production VPS** (`ops/docker-compose.vps.yml`) |
|--------|-----------------------------------|------------------|------------------------------------------------------|-----------------------------------------------------|
| **Ingress** | Traefik `:9567` | Often same as dev with real secrets + TLS experiments | Nginx `:80`/`:443` + mounted certs | Traefik `:80`/`:443` + Let’s Encrypt |
| **TLS** | HTTP (optional override ports) | Mixed | Files in `deploy/nginx/certs/` | ACME HTTP-01 (`ACME_EMAIL`, `PUBLIC_HOST`) |
| **Public routes** | SPA, API, `/internal`, `/metrics` alias, Mailhog, Traefik UI, OpenAPI | Tighten toward prod | SPA + API; nginx **404** `/internal`; optional 404 `/docs` | **Strict:** SPA + `/api/*` + `/healthz` + `/health/live` only |
| **Mailhog** | Yes | Optional | No | No |
| **Traefik dashboard** | Yes (`--api.insecure`) | Optional | N/A | **Off** by default |
| **Secrets** | `.env` / defaults | Strong passwords, real `SECRET_KEY` | `.env.production` | Same + `PUBLIC_HOST`, `ACME_EMAIL` |
| **Cookies** | `AUTH_COOKIE_SECURE` often false | HTTPS → true | `true` | `true` |
| **Logging** | text or json | json | json | json + Traefik access log |
| **Debug** | OpenAPI on, metrics exposed via dev routes | Can mirror prod flags | `EXPOSE_OPENAPI` from env | `EXPOSE_OPENAPI=false` default |

## Dev (default)

- **Compose file:** `ops/docker-compose.yml`
- **TLS:** Traefik on `:9567` or Vite on `:5173`; see [`local-ingress-routing.md`](local-ingress-routing.md).
- **Warning:** Dev Traefik exposes **high-risk surfaces** (dashboard, Mailhog, metrics). Use **only on loopback or trusted LAN** — see [`external-exposure-audit.md`](external-exposure-audit.md).

## Staging-like

- Same images as production; point at staging DB; use **Let’s Encrypt staging CA** (`ACME_CA_SERVER`) for VPS file, or self-signed nginx certs for `docker-compose.prod.yml`.
- Mirror `ENVIRONMENT=production` (or `staging` if you add app support) and **never** enable `ALLOW_INSECURE_SEED_CREDENTIALS`.

## Production (nginx stack)

- **Compose file:** `ops/docker-compose.prod.yml`
- **Edge:** `deploy/nginx/nginx.prod.conf` — gzip, static cache hints, CSP baseline, `/internal` denied.
- **Env:** `.env.production` from `.env.production.example`.

## Production (single-node VPS, internet)

- **Compose file:** `ops/docker-compose.vps.yml`
- **Docs:** [`vps-deployment.md`](vps-deployment.md), [`public-exposure-boundaries.md`](public-exposure-boundaries.md).
- **Deploy script:** [`scripts/deploy.sh`](../scripts/deploy.sh) (defaults to VPS compose).

## Secrets strategy

| Approach | When | Notes |
|----------|------|--------|
| Env file on host | Small teams, VMs | `chmod 600`; never commit `.env.production`. |
| Docker / Swarm secrets | Compose secrets, Swarm | Mount as files; map in entrypoint. |
| External manager (Vault, AWS SM, GCP SM) | Regulated / multi-env | Inject at deploy time. |

**Prevent dev defaults in prod:** `docker-entrypoint.sh` rejects weak `SECRET_KEY` and insecure seed credentials when `ENVIRONMENT=production`.

## Startup ordering

- **Postgres** health → **backend** migrates on start → **workers** / **Traefik** depend on healthy API where declared.

## TLS certificates (nginx path)

See `deploy/nginx/README.md` for self-signed lab certs and mounting `fullchain.pem` / `privkey.pem`.

## Related

- [`monitoring-and-metrics-exposure.md`](monitoring-and-metrics-exposure.md)  
- [`scaling-connection-pool.md`](scaling-connection-pool.md)
