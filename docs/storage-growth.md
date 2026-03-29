# Storage growth and performance

## Rough order of magnitude

Growth is dominated by:

- **Time-series observations** (`oil_benchmark_observations`, `state_fuel_prices`, related staging/raw if retained).
- **Operational history** (`ingestion_runs`, `alert_events`, `data_quality_findings`).
- **Auth audit** (refresh token / revocation tables if you log heavily).

Per day, row count scales with `(providers × frequency × granularity)`. A conservative planning estimate for three daily national/global feeds plus state-level gas:

- **Benchmark rows:** ~single digits to tens per day per benchmark series.
- **State gas rows:** up to `states × grades` per provider per day (order hundreds of rows/day for full US coverage).

Use `SELECT pg_total_relation_size('oil_benchmark_observations');` and the same for other large tables after a load test (`make simulate`).

## Indexes

Alembic migrations define indexes on observation dates, provider FKs, and alert/finding timestamps. After large backfills, run `ANALYZE` on hot tables (or rely on autovacuum stats).

## When to partition

Consider **native partitioning by month or year** on append-only time series when:

- A single table exceeds **tens of millions** of rows **and** queries are almost always time-bounded.
- Vacuum/backup windows stretch uncomfortably.

Until then, btree indexes on `(observation_date)` / `(price_date)` plus retention policy (`docs/data-retention.md`) are usually enough.

## Long-run verification

- Run `scripts/load_simulation.sh` (or extended backfills) and confirm:
  - No duplicate logical rows (enforced by unique constraints + `ON CONFLICT` where defined).
  - Query latency on dashboard endpoints stays within SLO (measure with metrics histograms).
