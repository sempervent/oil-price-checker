# ADR 0001 — FastAPI for the HTTP layer

## Context

We need a typed, high-performance API with automatic OpenAPI documentation, async database access, and straightforward dependency injection for auth.

## Decision

Use **FastAPI** with Pydantic v2 models for request/response validation.

## Consequences

+ Excellent OpenAPI output for frontend codegen and QA.  
+ Native async support pairs well with SQLAlchemy asyncio.  
- Heavier than a minimal Starlette app, but the productivity trade-off is favorable for this product surface area.
