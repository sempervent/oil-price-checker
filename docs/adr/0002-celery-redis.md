# ADR 0002 — Celery + Redis for scheduling

## Context

Ingestion sources update on different cadences and can be slow or flaky. Alert evaluation and health checks should not block HTTP requests.

## Decision

Use **Celery** workers with **Redis** as broker and result backend, plus Celery Beat for schedules.

## Consequences

+ Proven task queue with retries (via Tenacity at the HTTP layer) and isolated failure domains.  
+ Beat supports cron-style schedules per provider.  
- Additional moving parts to operate (worker/beat containers).  
