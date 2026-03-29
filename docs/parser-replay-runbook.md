# Parser replay runbook

## CLI

```bash
cd backend
opt-cli replay-payload list --provider eia --limit 20
opt-cli replay-payload parse --payload-id 42 --dry-run
# --write is blocked: destructive replay is not implemented by design
```

## What it does

1. **list** — joins `raw_source_payloads` with provider and optional `ingestion_runs` status.
2. **parse** — runs the **current** provider parser (`parse_stored_payload` in `eia.py` / `opec.py` / `aaa.py`) against stored JSON.
3. **compare** — reports parsed benchmark/state-fuel counts vs normalized rows linked to the same `ingestion_run_id` (count deltas only).

## Stored payload requirements

- **EIA**: `benchmarks[].response` and `retail.response` must contain full API JSON (current ingestion shape).
- **OPEC**: `xml_text` (truncated to `MAX_RAW_PAYLOAD_BYTES`).
- **AAA**: `html_text` (truncated).

Legacy rows without these fields return parser notes explaining that replay is not possible.

## Workflow

1. Identify failing run in Ops / DB.
2. `replay-payload parse --payload-id …` on staging.
3. Fix parser; bump `parser_version` on `source_providers`.
4. Re-enable provider if auto-quarantined; run manual ingest or wait for beat.

See also `docs/parser-drift-playbook.md`.
