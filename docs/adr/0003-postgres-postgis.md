# ADR 0003 — PostgreSQL + PostGIS

## Context

We need durable relational storage for time-series observations with strong uniqueness guarantees, plus optional server-side geometry for maps.

## Decision

Use **PostgreSQL 16** with **PostGIS** enabled.

## Consequences

+ Mature constraints & indexes for idempotent ingestion (`ON CONFLICT DO NOTHING`).  
+ PostGIS enables `/map/states` GeoJSON export when `states.geom` is populated.  
- Slightly heavier than SQLite (acceptable for the target deployment model).  
