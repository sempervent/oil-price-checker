# Session and authentication architecture

## Goals

- **No long-lived secrets in `localStorage` / `sessionStorage`** (XSS-resistant against simple token theft).
- **Refresh token** only in an **httpOnly** cookie (browser JS cannot read it).
- **Access token** (JWT) kept **in memory** (Pinia); lost on full page reload — restored via **silent refresh** using the cookie.
- **CSRF** double-submit (`GET /api/v1/auth/csrf` → cookie + `X-CSRF-Token` header) for mutating requests when enabled.
- **Durable logout**: access `jti` recorded in **PostgreSQL** (`revoked_access_jtis`) plus optional Redis denylist for speed.

## Modes

| Mode | When | Behavior |
|------|------|------------|
| Browser (dev/prod) | `ENVIRONMENT` not `test`, `AUTH_REFRESH_COOKIE_ENABLED=true` | Refresh cookie + optional CSRF |
| Tests / API clients | `ENVIRONMENT=test` or cookie disabled | Refresh token returned in JSON body (legacy) |

`ENVIRONMENT=test` forces cookie + CSRF off via settings overrides (`app/core/config.py`).

## Endpoints

- `GET /api/v1/auth/csrf` — issues CSRF cookie + token (when CSRF enabled).
- `POST /api/v1/auth/login` — sets refresh cookie when cookie mode on; returns `access_token` JSON only.
- `POST /api/v1/auth/refresh` — reads refresh from cookie or JSON body; rotates refresh server-side; returns new access token.
- `POST /api/v1/auth/logout` — revokes refresh family, inserts `revoked_access_jtis`, optional Redis denylist for current access `jti`.

## Frontend bootstrap

1. `bootstrapAuth()` fetches CSRF before mount (`frontend/src/main.ts`).
2. Router calls `trySilentRefresh()` before auth guards.
3. `useApi` sends `credentials: "include"` and CSRF header on POST/PATCH/DELETE.

## Operational notes

- **Same-origin**: Use the Vite dev proxy (`/api` → backend) or nginx in Compose so cookies are first-party.
- **`AUTH_COOKIE_SECURE`**: must be `true` behind HTTPS in production.
- **Cross-origin SPAs** (API on another domain) need `SameSite=None; Secure` and tighter CORS — not the default compose layout.

## Redis outage

- Refresh revocation remains in **Postgres** (`refresh_tokens`, `revoked_access_jtis`).
- Access denial: **Postgres `revoked_access_jtis` is authoritative**; Redis is an accelerator when `token_denylist_enabled` is on.
