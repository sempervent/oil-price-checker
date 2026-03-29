# Parser drift playbook

## Symptoms

- `ingestion_runs` with `failed` or `success` + `records_ingested = 0` while upstream is healthy
- `parser_notes` / `last_error` mentioning parse or empty data
- Alert noise from `source_stale` rules

## Steps

1. Open latest `raw_source_payloads` for the provider (`ingestion_run_id` join).
2. Compare payload shape to **tests/fixtures** for that provider; add a regression fixture.
3. Patch parser in the isolated module (`eia.py`, `opec.py`, `aaa.py`); bump `parser_version` on `source_providers`.
4. Run `opt-cli backfill --provider <code>` in staging.
5. If AAA: confirm `AAA_INGESTION_ENABLED` and legal/compliance sign-off before re-enabling at scale.

## Schema drift taxonomy (operational)

Use `last_error` prefixes consistently in future iterations: `network:`, `timeout:`, `auth:`, `parse:`, `empty:`, `freshness:`.
