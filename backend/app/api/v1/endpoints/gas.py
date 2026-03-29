from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database import get_db
from app.models.enums import BenchmarkCode, FuelGradeCode
from app.models.user import User
from app.schemas.api import StatePriceCurrent
from app.services.query_helpers import (
    CANONICAL_STATE_GAS_NOTE,
    benchmark_history,
    latest_state_prices_for_grade,
    state_grade_history,
)

router = APIRouter(prefix="/gas", tags=["gas"])


@router.get("/current", response_model=list[StatePriceCurrent])
async def current_gas(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_user)],
    grade: FuelGradeCode = Query(default=FuelGradeCode.regular),
) -> list[StatePriceCurrent]:
    rows = await latest_state_prices_for_grade(db, grade)
    return [
        StatePriceCurrent(
            state_postal=r.state.postal_code,
            state_name=r.state.name,
            fuel_grade=grade,
            price_per_gallon=r.price_per_gallon,
            price_date=r.price_date,
            source_code=r.provider.code if r.provider else "unknown",
            canonical_selection_note=CANONICAL_STATE_GAS_NOTE,
        )
        for r in rows
        if r.state
    ]


@router.get("/historical")
async def historical_gas(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_user)],
    state: str = Query(min_length=2, max_length=2),
    grade: FuelGradeCode = Query(default=FuelGradeCode.regular),
    start: date | None = Query(default=None),
    end: date | None = Query(default=None),
) -> list[dict]:
    end_d = end or date.today()
    start_d = start or (end_d - timedelta(days=365))
    rows = await state_grade_history(db, state.upper(), grade, start_d, end_d)
    return [
        {
            "date": r.price_date.isoformat(),
            "price": str(r.price_per_gallon),
            "source": r.provider.code if r.provider else None,
        }
        for r in rows
    ]


@router.get("/compare/crude-vs-state")
async def compare_crude_state(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_user)],
    state: str = Query(min_length=2, max_length=2),
    grade: FuelGradeCode = Query(default=FuelGradeCode.regular),
    benchmark: BenchmarkCode = Query(default=BenchmarkCode.wti),
    start: date | None = Query(default=None),
    end: date | None = Query(default=None),
) -> dict:
    end_d = end or date.today()
    start_d = start or (end_d - timedelta(days=365))
    gas = await state_grade_history(db, state.upper(), grade, start_d, end_d)
    oil = await benchmark_history(db, benchmark, start_d, end_d)
    return {
        "gas": [
            {"date": r.price_date.isoformat(), "price": str(r.price_per_gallon)} for r in gas
        ],
        "benchmark": benchmark.value,
        "oil": [
            {"date": r.observation_date.isoformat(), "price": str(r.price_usd_per_bbl)}
            for r in oil
        ],
    }
