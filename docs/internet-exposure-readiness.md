# Is this safe to expose publicly?

**Conditionally yes**, only if you deploy **`ops/docker-compose.vps.yml`** (or equivalent hardened edge) with:

- **DNS + Let’s Encrypt** correct for `PUBLIC_HOST`
- **Strong secrets** and **`CORS_ORIGINS`** matching your real `https://` origin
- **`EXPOSE_OPENAPI=false`** (default in VPS compose) so `/docs` and `/openapi.json` are not served by FastAPI
- **No** routing of `/internal/*`, `/metrics`, Mailhog, or Traefik dashboard to `0.0.0.0`
- **Ongoing** dependency updates, backups, and monitoring

This is **not** a WAF or CDN. Expect automated attacks on **`/api/v1/auth/*`** first; **Postgres/Redis connection limits** and **upstream provider quotas** are common first failures under load.

**Still needs a WAF/CDN layer** for serious internet exposure: bot management, geographic rules, managed rule sets, and edge caching for static assets at scale.

See [`external-exposure-audit.md`](external-exposure-audit.md) for attack surfaces and mitigations.
