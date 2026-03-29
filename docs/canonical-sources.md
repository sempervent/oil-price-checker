# Canonical source selection

## State retail gasoline (map / “current gas”)

For each `(state, fuel_grade, price_date)`, the API may hold rows from more than one `source_provider`. The read model picks **one** row per state using a fixed priority:

1. **EIA** (`eia`) — official API retail where published  
2. **AAA** (`aaa`) — supplemental public pages (optional, feature-flagged)

Implementation: `app/services/query_helpers.py` (`_source_priority`, `latest_state_prices_for_grade`).

The `/api/v1/gas/current` response includes `canonical_selection_note` repeating this policy for UI transparency.

## Oil benchmarks

Latest observation per `BenchmarkCode` is the most recent row for that code (not a multi-source merge in the current schema). WTI/Brent typically come from EIA; OPEC basket from OPEC.

## When sources disagree

Use alert rules such as **cross_source_divergence** and ops/provider status to detect divergence; reconciliation UI is future work.
