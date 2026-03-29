# Providers & integrations

## Priority order

1. **EIA** — official API for petroleum spot prices (`petroleum/pri/spt`) and, where facets align, weekly retail gasoline (`petroleum/pri/gnd`). Requires `EIA_API_KEY`.  
2. **OPEC** — Reference Basket via published XML/HTML archives (`OPEC_BASKET` benchmark). URLs and markup can change; parser notes surface in provider metadata.  
3. **AAA** — **Fallback / supplemental** ingestion from public `gasprices.aaa.com` pages.

## Compliance: AAA scraper

The AAA adapter (`app/providers/aaa.py`) is deliberately isolated:

- Uses a descriptive `User-Agent` and configurable delay (`AAA_REQUEST_DELAY_SECONDS`).  
- Performs defensive HTML/JSON heuristics; failures are non-fatal and recorded in `parser_notes` / provider `last_error`.  
- **Before increasing fetch frequency or running at scale**, review:

  - `https://gasprices.aaa.com/robots.txt`  
  - AAA terms of use / acceptable use policies  
  - Whether AAA offers a licensed data product better suited to production

If AAA objects or structure shifts materially:

- Set **`AAA_INGESTION_ENABLED=false`** to hard-disable fetches at runtime (returns a no-op ingest outcome), **and/or**
- Toggle **`source_providers.is_enabled`** via **Ops → Providers** or `PATCH /api/v1/ops/providers/{code}`.

Rely on EIA (+ optional future licensed feeds) when AAA is off.

## Circuit breaker

After repeated ingestion failures, `consecutive_failures` increments and `circuit_open_until` may block fetches until cooldown. Clear by fixing upstream issues and **enabling** the provider (PATCH sets failures to 0 when re-enabled).

## Metadata captured per observation

- Source code + parser version (on `source_providers`)  
- `fetched_at`, optional `published_at`  
- `confidence_notes` (human-readable parsing context)  
- Raw payload stored in `raw_source_payloads` where practical

## Extending providers

1. Add a class under `app/providers/`, subclassing `BasePriceProvider`.  
2. Register it in `app/providers/__init__.py:PROVIDER_REGISTRY`.  
3. Seed a `source_providers` row (CLI or migration).  
4. Add Celery beat entries with an appropriate cadence.
