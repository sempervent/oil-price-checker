# Deployment reality audit (brutal)

## 1. What breaks after 30 days continuous run?

| Failure mode | Reality | Mitigation / status |
|--------------|---------|---------------------|
| Disk full (Postgres WAL, logs, metrics cardinality) | **Breaks** writes; API may OOM | Monitor disk; log rotation; bounded metrics labels (already path groups). |
| `revoked_access_jtis` table growth | **Grows** with every logout until TTL cleanup | **Partial**: rows keyed by `expires_at`; add periodic `purge_expired_revoked_jtis` job (documented; optional cron). |
| `raw_source_payloads` growth | **Large** JSONB history | Document retention (`docs/data-retention.md`); partition threshold in `docs/storage-growth.md`. |
| Redis keys (rate limit, dedup, locks) | **Expire** with TTLs on dedup/locks; rate keys depend on limits lib | Mostly self-healing; **Redis restart** clears counters → brief rate-limit permissiveness, not data loss. |
| Celery result backend | Can fill Redis | Use result expiry or ignore results for ingest tasks. |
| Single Beat duplicate ticks + multi-worker | Duplicate tasks | **Mitigated**: ingest lock + dedup; **not eliminated** without single Beat. |
| Schema drift / garbage provider 24h | Bad rows possible until quarantine | **Mitigated**: auto-quarantine + **data quality findings** (this phase). |

## 2. What breaks if…

### Redis restarts

- **Rate limits**: counters reset → **more** requests allowed briefly (illusion of safety if you assumed hard caps).
- **JWT denylist**: **Postgres revocation still works**; Redis is accelerator only.
- **Refresh rotation / locks / dedup**: transient loss → duplicate ingest possible within dedup TTL, overlapping locks disappear.
- **SlowAPI with Redis URI**: if Redis **unreachable at process start**, limiter init **may fail** → API crash (depends on `limits`); **document**: use health checks and restart.

### Postgres restarts mid-ingestion

- **In-flight transaction**: rolls back; Celery retries → **idempotent inserts** (`ON CONFLICT DO NOTHING`) avoid duplicate business rows; **ingestion_run** may be left `running`/`failed` if crash between commits.
- **Two-phase raw vs normalize** (raw committed, then normalize): **orphan raw + failed run** possible → operator sees failed run + replay CLI.

### Provider returns malformed data 24h

- **Parse path**: errors bump drift counter → **auto-disable** at threshold.
- **Partially valid data**: could insert odd values → **data quality checks** flag anomalies (this phase).

### Celery workers double

- **Same provider ingest**: **Redis lock** reduces overlap; **dedup** reduces duplicate task effects.
- **Alert evaluation**: **no lock** → duplicate evaluations; **dedup on alert events** reduces spam (this phase).

## 3. Silent failures still possible

- **Metrics without alerting**: metrics exist but nobody pages → silent until dashboard checked.
- **Health `/live` vs `/ready`**: `/live` OK while DB down → **misconfigured LB** if only live is used.
- **Contract tests skipped** in CI → **green build, broken prod**.
- **CORS / cookie domain** mis-set → browser fails with generic console errors (not server logs).

## 4. Hidden assumptions

| Assumption | Where |
|------------|--------|
| Single Beat | `docs/distributed-scheduling-model.md` |
| Stable HTML/XML for OPEC/AAA | Provider parsers |
| EIA API key present for full fidelity | `EIAProvider` |
| Redis reachable for prod rate limits | `SLOWAPI_STORAGE_URI` |
| Same-origin or correct cookie policy | `docs/session-auth-architecture.md` |

---

## Top 10 operational risks

1. **Multi-Beat / duplicate alert evaluation** — *Partially mitigated* (event dedup), not eliminated.  
2. **Redis down at API boot with Redis SlowAPI** — *Risk*; document + prefer readiness.  
3. **Postgres partial commit during ingest** — *Mitigated* by idempotent writes + visible failed runs; not invisible.  
4. **Bad numeric data ingested** — *Was trust-based*; **now flagged** via data quality layer.  
5. **Alert spam** — *Was real*; **dedup window** on events.  
6. **Disk / retention** — *Operational*; documented thresholds.  
7. **TLS/cookie misconfiguration** — *Deployment*; prod compose + nginx template.  
8. **No chaos proof in CI** — *Manual* `scripts/chaos_test.sh`.  
9. **Revoked jti table unbounded** — *Needs periodic purge job* (documented).  
10. **LB only hitting `/live`** — *Illusion of safety*; document use `/ready`.

---

## Fixes applied in this phase (top risks)

- **Data quality findings** + API + Ops UI for suspect rows.  
- **Alert event dedup** (`dedup_key` + time window) + **acknowledge** lifecycle.  
- **Production compose + nginx** TLS template + stricter startup.  
- **Metrics**: ingestion duration, dedup suppressions, data quality counters.  
- **Scripts**: deploy, chaos, load simulation, release gate doc.  
- **Documentation**: Redis/Postgres behavior, storage growth, operator dashboards, chaos drills (`docs/chaos-testing.md`).
- **Release barrier**: operator sign-off checklist in `docs/release-gate.md`.
