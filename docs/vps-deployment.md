# VPS deployment (Traefik + Let’s Encrypt)

Use **`ops/docker-compose.vps.yml`** for a **single-node** internet-facing deployment with:

- **TLS** via Let’s Encrypt HTTP-01 (ports **80** and **443** must reach Traefik)
- **Strict routing**: only `https://${PUBLIC_HOST}/`, `/api/*`, `/healthz`, `/health/live`
- **No** Mailhog, **no** Traefik dashboard by default, **no** `/internal` or `/metrics` on the public listener

## DNS

1. Create an **A** (and **AAAA** if you use IPv6) record:  
   `your.app.example.com` → your VPS public IP.
2. Wait for propagation before first `up` (ACME validation hits your server on **:80**).

## Environment file

Copy `.env.production.example` to `.env.production` and set at minimum:

| Variable | Purpose |
|----------|---------|
| `PUBLIC_HOST` | Hostname only, e.g. `prices.example.com` (must match browser URL and TLS cert) |
| `ACME_EMAIL` | Let’s Encrypt registration email |
| `CORS_ORIGINS` | JSON array, e.g. `["https://prices.example.com"]` |
| `SECRET_KEY`, DB passwords, `SEED_ADMIN_*` | As in production |

### Staging certificates

To avoid staging limits while testing:

```bash
ACME_CA_SERVER=https://acme-staging-v02.api.letsencrypt.org/directory
```

Browsers will **not** trust staging certs — use `curl -k` or switch to production CA when going live.

### Local /etc/hosts testing

Point a fake hostname at `127.0.0.1` and use **self-signed** flow (`ops/docker-compose.prod.yml` + nginx certs) instead of this file — **Let’s Encrypt will not issue** for non-public hostnames. For local HTTPS + real domain shape, use a tunnel (e.g. Cloudflare Tunnel) or public DNS to a dev machine.

## Deploy

```bash
./scripts/deploy.sh
# or explicitly:
docker compose -f ops/docker-compose.vps.yml --env-file .env.production up -d --build
```

## HTTP → HTTPS

Traefik redirects **port 80** → **443** (301) via entrypoint redirection (see compose `command`).

## Cookies + CSRF

- Set **`AUTH_COOKIE_SECURE=true`** (already in VPS compose).
- **`CORS_ORIGINS`** must be the **https://** origin users type in the browser.
- Do not serve the SPA from a different registrable domain than the API unless you intend true cross-site semantics.

## Traefik dashboard (debug only)

Default **`docker-compose.vps.yml` does not enable** `--api.dashboard` / `--api.insecure`.

To debug routing **temporarily**:

1. Add a **compose override** that binds Traefik’s API to **127.0.0.1** on the host (e.g. publish `127.0.0.1:8080:8080`) and enable dashboard with auth — **or**
2. `docker compose exec traefik sh` and inspect static config / logs — **or**
3. Use `traefik healthcheck` / access logs on disk.

Do **not** expose an insecure dashboard on `0.0.0.0`.

## Rollback

Docker Compose does not provide automatic rollback. **Documented approach:**

1. Keep previous image tags: `docker compose ... build` with explicit `image: myregistry/opt-api:TAG`.
2. To revert: `docker compose ... up -d --no-build` after resetting `image:` to the previous tag, or `docker compose pull` an older tag.
3. DB migrations: forward-only in this repo; restore from backup if a migration is bad (`docs/backup-restore.md`).

See [`scripts/deploy.sh`](../scripts/deploy.sh) for optional `git pull`.

## Related docs

- [`external-exposure-audit.md`](external-exposure-audit.md)  
- [`public-exposure-boundaries.md`](public-exposure-boundaries.md)  
- [`monitoring-and-metrics-exposure.md`](monitoring-and-metrics-exposure.md)
