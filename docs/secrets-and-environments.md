# Secrets and environment matrix

| Variable | dev | staging | production |
|----------|-----|---------|------------|
| `ENVIRONMENT` | `dev` | `staging` | `production` |
| `SECRET_KEY` | any (avoid sharing) | ≥32 random chars | ≥32 random chars, not in weak list |
| `SEED_ADMIN_PASSWORD` | demo OK | strong | strong; default blocked unless `ALLOW_INSECURE_SEED_CREDENTIALS=true` |
| `EIA_API_KEY` | optional | recommended | recommended |
| `AAA_INGESTION_ENABLED` | usually `true` | review compliance | often `false` unless approved |
| `READINESS_CHECK_MIGRATIONS` | optional | `true` | `true` |
| `LOG_FORMAT` | `text` or `json` | `json` | `json` |

## Rotation

1. Generate new `SECRET_KEY`; deploy; **all access/refresh tokens become invalid** for HS256 rotation — plan a maintenance window or dual-key signing (not implemented).
2. Rotate DB credentials via controlled `ALTER ROLE` + rolling restart.
3. Rotate `EIA_API_KEY` in EIA portal; update secret store; redeploy workers + API.

## Logging

Passwords, refresh tokens, and raw API keys must **never** appear in logs. Structured JSON logs use `request_id` for correlation.
