from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import IngestionRunStatus

if TYPE_CHECKING:
    from app.models.provider import SourceProvider


class IngestionRun(Base):
    __tablename__ = "ingestion_runs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    source_provider_id: Mapped[int] = mapped_column(
        ForeignKey("source_providers.id"), nullable=False, index=True
    )
    status: Mapped[IngestionRunStatus] = mapped_column(
        Enum(IngestionRunStatus), default=IngestionRunStatus.pending, nullable=False
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    records_ingested: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    celery_task_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    correlation_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    trigger_source: Mapped[str | None] = mapped_column(String(32), nullable=True)

    provider: Mapped["SourceProvider"] = relationship("SourceProvider", back_populates="runs")


class RawSourcePayload(Base):
    __tablename__ = "raw_source_payloads"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    source_provider_id: Mapped[int] = mapped_column(
        ForeignKey("source_providers.id"), nullable=False, index=True
    )
    ingestion_run_id: Mapped[int | None] = mapped_column(
        ForeignKey("ingestion_runs.id"), nullable=True, index=True
    )
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    content_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)

    provider: Mapped["SourceProvider"] = relationship(
        "SourceProvider", back_populates="payloads"
    )
