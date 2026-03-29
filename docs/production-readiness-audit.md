# Production readiness audit (baseline → hardened)

**Scope:** Repository `oil-price-tracker` as of hardening pass start.  
**Method:** Static review of auth, API, workers, data layer, containers, frontend, tests, and ops docs.

---

## 1. Executive summary

The application had a coherent architecture (FastAPI, Celery, PostGIS, Vue 3, providers) suitable for local and pilot deployments. **Gaps typical of “near-production”** included: long-lived JWTs without refresh/revocation, permissive defaults (`SECRET_KEY`, admin password), weak login abuse controls, minimal API error consistency, limited observability (unstructured logs, no metrics), Celery tasks without retries/locks, optional CDN dependency for maps, and thin backup/verification automation.

This document records **pre-hardening findings** and the **mitigations implemented** in the same change series (see git history / `docs/production-hardening-summary.md`).

---

## 2. Risk matrix (pre-hardening)

| ID | Area | Severity | Finding |
|----|------|----------|---------|
| C1 | Auth | **Critical** | 24h access JWT, no refresh/revocation; logout did not invalidate tokens |
| C2 | Secrets | **Critical** | Default `SECRET_KEY` and documented default admin password acceptable in dev only |
| H1 | Auth | **High** | No brute-force / rate limits on login or signup |
| H2 | Passwords | **High** | bcrypt-only; no enforced complexity in production profile |
| H3 | API | **High** | Stack traces / raw `HTTPException` detail could leak internals |
| H4 | Ops | **High** | Celery ingest task swallowed failures without retry policy; overlapping runs possible |
| H5 | Provider | **High** | AAA scraping always on; no feature flag or circuit-style backoff in DB |
| M1 | Observability | **Medium** | No structured logs, request correlation, or Prometheus metrics |
| M2 | DB | **Medium** | Some time-series and ops queries lacked supporting indexes |
| M3 | Frontend | **Medium** | Tokens in `localStorage`; CDN map asset; limited degraded/empty states |
| M4 | Docker | **Medium** | Processes ran as root; no explicit resource/restart guidance in compose |
| M5 | Backup | **Medium** | No scripted backup/restore or PITR documentation |
| L1 | CSRF | **Low** | Bearer tokens in SPA avoid CSRF on API; cookie auth not primary |
| L2 | Migration | **Low** | No automated migration smoke in CI script (addressed via Makefile target) |

---

## 3. Detailed findings (by category)

### Auth / session
- **JWT:** HS256 only; long expiry; no `jti`; no server-side invalidation on logout.
- **Mitigation:** Short-lived access tokens with `jti`, Redis-backed denylist on logout, refresh tokens (hashed at rest) with rotation and DB revocation.

### Password handling
- **bcrypt** via passlib; reasonable but Argon2id preferred for new passwords.
- **Mitigation:** Passlib context **argon2 + bcrypt** (verify both; hash new with Argon2id parameters).

### Admin bootstrap
- **Seeded admin** with env password; unsafe if `ENVIRONMENT=production` and defaults kept.
- **Mitigation:** `ENVIRONMENT=production` rejects default secret and default seed password unless `ALLOW_INSECURE_SEED_CREDENTIALS=true` (explicit escape hatch).

### Secrets / env
- Single `Settings` class; no explicit environment profile validation.
- **Mitigation:** `ENVIRONMENT` enum + validators; documentation in `docs/secrets-and-environments.md`.

### API validation / errors
- Mixed `detail` shapes; no global envelope.
- **Mitigation:** `APIError` schema + global handlers; `request_id` in responses.

### Rate limiting
- None on sensitive routes.
- **Mitigation:** `slowapi` limits on login, signup, refresh, manual ingest (see `app/api/rate_limits.py`).

### CORS / proxy trust
- CORS allow credentials with configurable origins.
- **Mitigation:** Docs for reverse proxy and `TRUSTED_PROXY_IPS` / `FORWARDED_ALLOW_IPS` notes; optional Uvicorn proxy headers (documented).

### SQL / ORM
- Parameterized queries throughout; no raw string SQL in routers.
- **Ongoing:** Maintain discipline on new queries.

### Celery reliability
- Ingest task no `autoretry`, no lock.
- **Mitigation:** `autoretry`, `acks_late`, Redis lock per provider, failure counter on `source_providers`.

### Ingestion idempotency
- `ON CONFLICT DO NOTHING` already present.
- **Mitigation:** Documented + lock reduces double-run races.

### Frontend auth
- Token in localStorage.
- **Mitigation:** Refresh flow + `sessionStorage` for refresh token option documented; move to httpOnly cookies deferred (requires CSRF strategy).

### XSS
- Vue escapes by default; avoid `v-html` on user content (none added).

### Docker
- Root user.
- **Mitigation:** Non-root runtime user in Dockerfiles; compose `restart` policies.

### Readiness / liveness
- Basic live/ready; no migration version check.
- **Mitigation:** Ready endpoint optionally checks Alembic head (config flag).

### Backup / recovery
- No scripts.
- **Mitigation:** `ops/scripts/backup.sh`, `restore.sh`, `docs/backup-restore.md`.

### Tests
- Parser/unit tests only; no auth integration tests.
- **Mitigation:** New tests for password policy, token refresh, rate limit smoke (where feasible).

---

## 4. Residual risks (post-hardening)

- **AAA HTML** remains structurally brittle; feature flag and circuit counters reduce blast radius, not eliminate maintenance.
- **JWT denylist** is Redis-backed; Redis loss before TTL expiry could theoretically allow a logged-out token (mitigated by short access TTL).
- **Horizontal Celery beat** must remain single-scheduler unless replaced with Redis lock or external scheduler (documented).
- **Full cookie + CSRF** session model not implemented; SPA + Bearer remains the supported pattern with documented limitations.

---

## 5. Verification commands

See `Makefile` target `verify` and `docs/production-hardening-summary.md`.
