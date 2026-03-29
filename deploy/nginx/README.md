# NGINX production edge

## Files

- `nginx.prod.conf` — TLS termination, HSTS, reverse proxy to `frontend:80` and `backend:8000`.
- `certs/` — TLS material (**never commit real keys**).

## Self-signed (local / lab)

```bash
mkdir -p deploy/nginx/certs
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout deploy/nginx/certs/privkey.pem \
  -out deploy/nginx/certs/fullchain.pem \
  -subj "/CN=localhost"
```

Browser will warn; use for Compose prod profile only on trusted networks.

## Real certificates

Use Let's Encrypt (certbot on host or sidecar), or your CA. Concatenate full chain to `fullchain.pem` and private key to `privkey.pem`.

## Cookie / CORS

- Set `CORS_ORIGINS` to your public `https://` origin.
- `AUTH_COOKIE_SECURE=true` in production (already in `docker-compose.prod.yml`).
- SPA and API share one host via nginx → first-party cookies and `SameSite=Lax` work.

## Metrics

`/internal/metrics` is **blocked** at nginx; expose only on an internal scrape path or sidecar if needed.
