"""Read-model helpers for dashboard and trends."""

from collections.abc import Sequence
from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.enums import BenchmarkCode, FuelGradeCode
from app.models.geo import State
from app.models.pricing import FuelGrade, OilBenchmarkObservation, StateFuelPrice
from app.models.provider import SourceProvider


def _source_priority(code: str) -> int:
    order = {"eia": 0, "opec": 1, "aaa": 2}
    return order.get(code, 9)


CANONICAL_STATE_GAS_NOTE = (
    "Per-row source is the winning publisher for that state/date/grade: "
    "EIA retail (priority 1) is preferred over AAA (priority 2) when both exist; "
    "see docs/canonical-sources.md."
)


async def latest_benchmarks(session: AsyncSession) -> list[OilBenchmarkObservation]:
    out: list[OilBenchmarkObservation] = []
    for code in BenchmarkCode:
        row = await session.scalar(
            select(OilBenchmarkObservation)
            .options(
                joinedload(OilBenchmarkObservation.provider),  # type: ignore[arg-type]
            )
            .where(OilBenchmarkObservation.benchmark_code == code)
            .order_by(
                OilBenchmarkObservation.observation_date.desc(),
                OilBenchmarkObservation.id.desc(),
            )
            .limit(1)
        )
        if row:
            out.append(row)
    return out


async def latest_state_prices_for_grade(
    session: AsyncSession, grade: FuelGradeCode
) -> list[StateFuelPrice]:
    fg = await session.scalar(select(FuelGrade).where(FuelGrade.code == grade))
    if fg is None:
        return []
    latest_date = await session.scalar(
        select(func.max(StateFuelPrice.price_date)).where(StateFuelPrice.fuel_grade_id == fg.id)
    )
    if latest_date is None:
        return []
    rows = (
        await session.scalars(
            select(StateFuelPrice)
            .options(joinedload(StateFuelPrice.state), joinedload(StateFuelPrice.provider))  # type: ignore[arg-type]
            .where(
                StateFuelPrice.fuel_grade_id == fg.id,
                StateFuelPrice.price_date == latest_date,
            )
        )
    ).all()
    best: dict[int, StateFuelPrice] = {}
    for r in rows:
        code = r.provider.code if r.provider else ""
        cur = best.get(r.state_id)
        if cur is None:
            best[r.state_id] = r
            continue
        cur_code = cur.provider.code if cur.provider else ""
        if _source_priority(code) < _source_priority(cur_code):
            best[r.state_id] = r
    return list(best.values())


async def benchmark_history(
    session: AsyncSession, code: BenchmarkCode, start: date, end: date
) -> Sequence[OilBenchmarkObservation]:
    return (
        await session.scalars(
            select(OilBenchmarkObservation)
            .options(joinedload(OilBenchmarkObservation.provider))  # type: ignore[arg-type]
            .where(
                OilBenchmarkObservation.benchmark_code == code,
                OilBenchmarkObservation.observation_date >= start,
                OilBenchmarkObservation.observation_date <= end,
            )
            .order_by(OilBenchmarkObservation.observation_date.asc())
        )
    ).all()


async def state_grade_history(
    session: AsyncSession, postal: str, grade: FuelGradeCode, start: date, end: date
) -> Sequence[StateFuelPrice]:
    st = await session.scalar(select(State).where(State.postal_code == postal.upper()))
    fg = await session.scalar(select(FuelGrade).where(FuelGrade.code == grade))
    if st is None or fg is None:
        return []
    return (
        await session.scalars(
            select(StateFuelPrice)
            .options(joinedload(StateFuelPrice.provider))  # type: ignore[arg-type]
            .where(
                StateFuelPrice.state_id == st.id,
                StateFuelPrice.fuel_grade_id == fg.id,
                StateFuelPrice.price_date >= start,
                StateFuelPrice.price_date <= end,
            )
            .order_by(StateFuelPrice.price_date.asc())
        )
    ).all()


async def compute_movers(
    session: AsyncSession, grade: FuelGradeCode, window_days: int
) -> list[dict]:
    """Return largest absolute changes over window (requires two observations per state)."""

    fg = await session.scalar(select(FuelGrade).where(FuelGrade.code == grade))
    if fg is None:
        return []
    from datetime import timedelta

    end = await session.scalar(select(func.max(StateFuelPrice.price_date)).where(StateFuelPrice.fuel_grade_id == fg.id))
    if end is None:
        return []
    start = end - timedelta(days=window_days)
    states = (await session.scalars(select(State))).all()
    movers: list[dict] = []
    for st in states:
        recent = await session.scalar(
            select(StateFuelPrice.price_per_gallon)
            .where(
                StateFuelPrice.state_id == st.id,
                StateFuelPrice.fuel_grade_id == fg.id,
                StateFuelPrice.price_date == end,
            )
            .limit(1)
        )
        past = await session.scalar(
            select(StateFuelPrice.price_per_gallon)
            .where(
                StateFuelPrice.state_id == st.id,
                StateFuelPrice.fuel_grade_id == fg.id,
                StateFuelPrice.price_date <= start,
            )
            .order_by(StateFuelPrice.price_date.desc())
            .limit(1)
        )
        if recent is None or past is None:
            continue
        diff = recent - past
        pct: Decimal | None
        try:
            pct = (diff / past) * Decimal(100) if past != 0 else None
        except Exception:  # noqa: BLE001
            pct = None
        movers.append(
            {
                "state_postal": st.postal_code,
                "state_name": st.name,
                "fuel_grade": grade,
                "change_abs": diff,
                "change_pct": pct,
                "window": f"{window_days}d",
            }
        )
    movers.sort(key=lambda m: abs(float(m["change_abs"])), reverse=True)
    return movers[:20]
