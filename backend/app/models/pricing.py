from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import BenchmarkCode, FuelGradeCode

if TYPE_CHECKING:
    from app.models.geo import State
    from app.models.provider import SourceProvider


class FuelGrade(Base):
    __tablename__ = "fuel_grades"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    code: Mapped[FuelGradeCode] = mapped_column(Enum(FuelGradeCode), unique=True, nullable=False)
    label: Mapped[str] = mapped_column(String(64), nullable=False)


class OilBenchmarkObservation(Base):
    __tablename__ = "oil_benchmark_observations"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    benchmark_code: Mapped[BenchmarkCode] = mapped_column(Enum(BenchmarkCode), nullable=False)
    observation_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    price_usd_per_bbl: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    source_provider_id: Mapped[int] = mapped_column(
        ForeignKey("source_providers.id"), nullable=False, index=True
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    confidence_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    ingestion_run_id: Mapped[int | None] = mapped_column(
        ForeignKey("ingestion_runs.id"), nullable=True
    )

    provider: Mapped["SourceProvider"] = relationship("SourceProvider")

    __table_args__ = (
        UniqueConstraint(
            "benchmark_code",
            "observation_date",
            "source_provider_id",
            name="uq_oil_benchmark_observation",
        ),
    )


class StateFuelPrice(Base):
    __tablename__ = "state_fuel_prices"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    state_id: Mapped[int] = mapped_column(ForeignKey("states.id"), nullable=False, index=True)
    fuel_grade_id: Mapped[int] = mapped_column(
        ForeignKey("fuel_grades.id"), nullable=False, index=True
    )
    price_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    price_per_gallon: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)
    source_provider_id: Mapped[int] = mapped_column(
        ForeignKey("source_providers.id"), nullable=False, index=True
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    confidence_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    ingestion_run_id: Mapped[int | None] = mapped_column(
        ForeignKey("ingestion_runs.id"), nullable=True
    )

    state: Mapped["State"] = relationship("State", back_populates="fuel_prices")
    fuel_grade: Mapped["FuelGrade"] = relationship("FuelGrade")
    provider: Mapped["SourceProvider"] = relationship("SourceProvider")

    __table_args__ = (
        UniqueConstraint(
            "state_id",
            "fuel_grade_id",
            "price_date",
            "source_provider_id",
            name="uq_state_fuel_price",
        ),
    )
