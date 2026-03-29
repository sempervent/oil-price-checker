# ADR 0005 — Provider abstraction

## Context

Multiple legal sources exist with different formats (JSON API, XML, HTML). The system must stay auditable and extensible.

## Decision

Introduce `BasePriceProvider` adapters returning normalized dataclasses, persist raw payloads, and register providers in code + database.

## Consequences

+ New sources can be added without rewriting core ingestion.  
+ Raw JSON/XML/HTML supports forensic debugging.  
- Each provider still needs bespoke parsing and operational monitoring.  
