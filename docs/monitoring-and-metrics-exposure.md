# Monitoring, metrics, and logs (external exposure)

## Prometheus metrics (`/internal/metrics`)

- The app exposes Prometheus text at **`GET /internal/metrics`** when `EXPOSE_METRICS=true` (default in many profiles).
- **Do not** put this path on a **public** Traefik or nginx router. The VPS compose file **does not** route `/internal` or `/metrics` to the backend on the internet listener.
- **Scrape strategy:**
  - Run Prometheus on the **same Docker network** as `backend` and scrape `http://backend:8000/internal/metrics`, **or**
  - Expose a **loopback-only** or **VPN-only** listener that forwards to the backend, **or**
  - Use a sidecar / agent that reads metrics internally and ships to a SaaS.

If you must expose metrics through an edge, use **mTLS**, **IP allowlist**, or **basic auth** middleware in Traefik — not included by default.

## Public health endpoints

| Endpoint | Data |
|----------|------|
| `GET /healthz` | `{"status":"ok"}` only — **recommended** for anonymous external probes. |
| `GET /api/v1/health/live` | Process up. |
| `GET /api/v1/health/ready` | DB + Redis (+ migrations flag) — useful behind LB; slightly more revealing. |

VPS Traefik routes **`/healthz`** and **`/health/live`**; **`/api/v1/health/ready`** is still under `PathPrefix(/api)` so it remains reachable on the public host. To hide it, narrow the Traefik rule (advanced).

## Logging

- **`LOG_FORMAT=json`** in production simplifies shipping to ELK/Loki/CloudWatch.
- **Production-safe logs:** avoid logging bodies, tokens, or refresh cookies. Request IDs (`X-Request-ID`) are preferred for correlation.
- **Options:** Docker logging driver → collector; file tail → Vector/Fluent Bit; sidecar agent.

## Traefik access logs

`docker-compose.vps.yml` enables **`--accesslog=true`**. Rotate or ship logs via your platform; they contain URLs and client IPs (PII in some jurisdictions).
