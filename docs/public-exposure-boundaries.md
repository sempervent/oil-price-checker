# Public vs private exposure boundaries

## Who owns what

| Layer | Public internet | Private / operator |
|-------|-----------------|---------------------|
| **Traefik (VPS)** | `443` TLS: SPA + API + minimal health only | Dashboard off by default; enable only via compose override + loopback/VPN |
| **FastAPI** | Routed paths only | `/internal/metrics` reachable only if something routes to it (must not on public edge) |
| **NGINX (static)** | HTML/JS/CSS | No `/api` proxy in Traefik+VPS layout (Traefik → backend directly for API) |
| **Mailhog** | **Never** in `docker-compose.vps.yml` | Dev compose only, localhost-oriented |
| **Replay (`opt-cli`)** | N/A | Requires container/SSH + DB — not HTTP |

## Dev (`ops/docker-compose.yml`)

- **Purpose:** developer productivity.  
- **Exposes:** Mailhog, Traefik dashboard, `/metrics` alias, OpenAPI, `/internal` — **acceptable only on loopback or trusted LAN**.  
- **Labeling:** `docs/local-ingress-routing.md` states dev-only dashboard (`--api.insecure=true`).

## Production VPS (`ops/docker-compose.vps.yml`)

- **TLS:** Let’s Encrypt HTTP-01 on port 80; HTTPS on 443; HTTP → HTTPS redirect.  
- **Routers:** Strict `Host(${PUBLIC_HOST})` match — no accidental open routers on wrong host.  
- **Not included:** Mailhog; Traefik dashboard (default); internal metrics path.

## Production nginx stack (`ops/docker-compose.prod.yml`)

- TLS via mounted certs; nginx already **returns 404** for `/internal/`.  
- Keep **metrics** off public `location` blocks (do not add `/internal/metrics` to nginx).

## Cookies + CSRF on a real domain

- Set **`AUTH_COOKIE_SECURE=true`** and **`CORS_ORIGINS=["https://your.domain"]`**.  
- CSRF double-submit compares header to cookie on **same-site** requests; **HTTPS** is required for meaningful `Secure` cookies.  
- Do not mix `http://` and `https://` origins for the same deployment.

## Monitoring

- **Scrape Prometheus** from a private interface (e.g. second Traefik entrypoint on `127.0.0.1`, sidecar, or `docker network` only).  
- **Never** put `/metrics` on a public router.  
- **`/healthz`**: minimal JSON for external probes; no DB/redis strings.

See [`monitoring-and-metrics-exposure.md`](monitoring-and-metrics-exposure.md).
