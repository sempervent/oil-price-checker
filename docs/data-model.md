# Data model

## Core dimensions

| Table | Purpose |
| --- | --- |
| `states` | U.S. states + DC with FIPS, postal code, name, optional PostGIS `geom`. |
| `fuel_grades` | Canonical grade enum (`REGULAR`, `MIDGRADE`, `PREMIUM`, `DIESEL`, `E85`). |
| `source_providers` | Registry of adapters (`eia`, `opec`, `aaa`) with cadence, parser version, freshness expectations, compliance notes. |

## Time series

| Table | Grain | Uniqueness |
| --- | --- | --- |
| `oil_benchmark_observations` | Daily (or source-native) USD/bbl per benchmark | `(benchmark_code, observation_date, source_provider_id)` |
| `state_fuel_prices` | Daily/weekly per state + grade + source | `(state_id, fuel_grade_id, price_date, source_provider_id)` |

Historical rows are **append-only / non-destructive**; re-ingestion uses `ON CONFLICT DO NOTHING`.

## Operations & audit

| Table | Purpose |
| --- | --- |
| `ingestion_runs` | Per-fetch lifecycle, counts, errors, optional Celery task id. |
| `raw_source_payloads` | JSONB snapshots for replay/debug (trimming/archival policy is operational). |
| `source_health_checks` | Point-in-time freshness snapshots from scheduled tasks. |
| `audit_log` | Security-relevant actions (approvals, logouts, etc.). |

## Accounts & access

| Table | Purpose |
| --- | --- |
| `users` | Email login, bcrypt password hash, `role`, `approval_status`, activation timestamps. |
| `account_approvals` | Workflow rows tied to signup/review events. |

## Alerting

| Table | Purpose |
| --- | --- |
| `alert_rules` | Typed rule with JSON `config`, optional owner, enable flag. |
| `alert_events` | Emitted when evaluator matches a rule (severity + structured context). |

Rule types include thresholds, percent moves, source staleness, crude spikes, z-score anomalies, cross-source tolerance checks, and a lightweight scheduled comparison hook.

## Indexing strategy

- Time filters on `observation_date` / `price_date`.  
- Foreign keys to `states`, `fuel_grades`, `source_providers` for joins in dashboard and map endpoints.  
- PostGIS spatial index (GiST) automatically for `states.geom` when populated.
