from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.celery_app import celery_app
from app.db_sync import sync_session_factory
from app.models.alert import SourceHealthCheck
from app.models.provider import SourceProvider


@celery_app.task(name="record_source_health")
def record_source_health() -> dict:
    session_factory = sync_session_factory()
    now = datetime.now(tz=UTC)
    out: list[dict] = []
    with session_factory() as session:
        providers = session.scalars(select(SourceProvider)).all()
        for p in providers:
            stale = True
            details = "never fetched"
            if p.last_successful_fetch_at:
                age = now - p.last_successful_fetch_at
                max_age = timedelta(hours=p.expected_freshness_hours)
                stale = age > max_age
                details = f"last_success={p.last_successful_fetch_at.isoformat()} age_hours={age.total_seconds()/3600:.2f}"
            healthy = not stale and p.is_enabled and p.last_error is None
            session.add(
                SourceHealthCheck(
                    source_provider_id=p.id,
                    healthy=healthy,
                    details=details if healthy else (p.last_error or details),
                )
            )
            out.append({"code": p.code, "healthy": healthy})
        session.commit()
    return {"checked": len(out), "providers": out}
