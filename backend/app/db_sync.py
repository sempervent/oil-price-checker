from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


@lru_cache
def _engine() -> Engine:
    settings = get_settings()
    return create_engine(
        str(settings.database_url_sync),
        pool_pre_ping=True,
        future=True,
        pool_size=settings.database_pool_size,
        max_overflow=settings.database_max_overflow,
    )


def sync_session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=_engine(), autoflush=False, autocommit=False, future=True)
