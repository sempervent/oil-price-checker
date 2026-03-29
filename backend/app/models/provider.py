from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.ingestion import IngestionRun, RawSourcePayload


class SourceProvider(Base):
    __tablename__ = "source_providers"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    base_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    parser_version: Mapped[str] = mapped_column(String(32), default="1.0.0", nullable=False)
    fetch_cadence_seconds: Mapped[int] = mapped_column(Integer, default=3600, nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    compliance_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_successful_fetch_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    expected_freshness_hours: Mapped[float] = mapped_column(Float, default=48.0, nullable=False)
    consecutive_failures: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    circuit_open_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    schema_drift_failures: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    auto_disabled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    auto_disabled_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    runs: Mapped[list["IngestionRun"]] = relationship("IngestionRun", back_populates="provider")
    payloads: Mapped[list["RawSourcePayload"]] = relationship(
        "RawSourcePayload", back_populates="provider"
    )
