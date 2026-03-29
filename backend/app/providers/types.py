from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from app.models.enums import BenchmarkCode, FuelGradeCode


@dataclass(frozen=True)
class BenchmarkPoint:
    benchmark: BenchmarkCode
    observation_date: date
    price_usd_per_bbl: Decimal
    published_at: datetime | None = None
    confidence_notes: str | None = None


@dataclass(frozen=True)
class StateFuelPoint:
    state_postal: str
    grade: FuelGradeCode
    price_date: date
    price_per_gallon: Decimal
    published_at: datetime | None = None
    confidence_notes: str | None = None


@dataclass
class ProviderFetchResult:
    benchmarks: list[BenchmarkPoint] = field(default_factory=list)
    state_fuels: list[StateFuelPoint] = field(default_factory=list)
    raw_payload: dict[str, Any] = field(default_factory=dict)
    parser_notes: str | None = None
