# Data retention and growth

## Current behavior

- Historical prices use idempotent inserts; no automatic deletion.
- Raw payloads accumulate for audit/replay.

## When to act

| Signal | Suggested action |
|--------|------------------|
| `raw_source_payloads` > tens of millions of rows | Move cold data to object storage; keep metadata row; or partition by month |
| `source_health_checks` dominates disk | Partition or truncate > 90 days |
| `audit_log` large | Export to SIEM; truncate/archive > 1 year |
| Query latency on time-range scans | Add BRIN/partition on `price_date` / `observation_date` |

## Partitioning

Not implemented in this repository. If monthly row counts exceed **~5M** for `state_fuel_prices` or `oil_benchmark_observations`, adopt native Postgres partitioning by `price_date` / `observation_date` with a migration plan and backfill strategy.
