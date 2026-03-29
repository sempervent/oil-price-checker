# ADR 0006 — AAA as fallback/supplemental, not primary

## Context

Retail gasoline prices at the state level are not always available from a single free API with uniform grades and freshness. AAA publishes consumer-facing averages.

## Decision

Treat **AAA scraping** as **priority 4**, isolated in `app/providers/aaa.py`, rate-limited, and documented under compliance review. Primary structured data should come from **EIA** where available.

## Consequences

+ Reduces legal/operational risk versus treating scraping as authoritative.  
+ Keeps a safety net when EIA facets do not cover a desired grade/state combination.  
- HTML parsers require ongoing maintenance.  
