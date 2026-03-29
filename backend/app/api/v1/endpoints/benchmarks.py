from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database import get_db
from app.models.enums import BenchmarkCode, FuelGradeCode
from app.models.user import User
from app.schemas.api import BenchmarkCurrent, Mover
from app.services.query_helpers import (
    benchmark_history,
    compute_movers,
    latest_benchmarks,
)

router = APIRouter(prefix="/benchmarks", tags=["benchmarks"])


@router.get("/current", response_model=list[BenchmarkCurrent])
async def current_benchmarks(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_user)],
) -> list[BenchmarkCurrent]:
    rows = await latest_benchmarks(db)
    return [
        BenchmarkCurrent(
            benchmark=r.benchmark_code,
            price_usd_per_bbl=r.price_usd_per_bbl,
            observation_date=r.observation_date,
            source_code=r.provider.code if r.provider else "unknown",
            fetched_at=r.fetched_at,
        )
        for r in rows
    ]


@router.get("/historical")
async def historical(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_user)],
    code: BenchmarkCode = Query(default=BenchmarkCode.wti),
    start: date | None = Query(default=None),
    end: date | None = Query(default=None),
) -> list[dict]:
    end_d = end or date.today()
    start_d = start or (end_d - timedelta(days=365))
    rows = await benchmark_history(db, code, start_d, end_d)
    return [
        {
            "date": r.observation_date.isoformat(),
            "price": str(r.price_usd_per_bbl),
            "source": r.provider.code if r.provider else None,
        }
        for r in rows
    ]


@router.get("/movers", response_model=list[Mover])
async def movers(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_user)],
    grade: FuelGradeCode = Query(default=FuelGradeCode.regular),
    window_days: int = Query(default=7, ge=1, le=365),
) -> list[Mover]:
    raw = await compute_movers(db, grade, window_days)
    return [Mover(**m) for m in raw]
