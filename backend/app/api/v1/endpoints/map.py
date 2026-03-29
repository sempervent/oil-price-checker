import json
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from geoalchemy2.functions import ST_AsGeoJSON
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database import get_db
from app.models.enums import FuelGradeCode
from app.models.geo import State
from app.models.user import User
from app.services.query_helpers import latest_state_prices_for_grade

router = APIRouter(prefix="/map", tags=["map"])


@router.get("/states")
async def map_states(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_user)],
    grade: FuelGradeCode = Query(default=FuelGradeCode.regular),
) -> dict[str, Any]:
    prices = {r.state_id: r for r in await latest_state_prices_for_grade(db, grade)}
    geo_result = await db.execute(
        select(
            State.id,
            State.postal_code,
            State.name,
            State.fips,
            ST_AsGeoJSON(State.geom),
        )
    )
    features: list[dict[str, Any]] = []
    for sid, postal, name, fips, geo in geo_result.all():
        p = prices.get(sid)
        geom_json: dict[str, Any] | None = None
        if geo is not None:
            geom_json = json.loads(geo)
        features.append(
            {
                "type": "Feature",
                "id": postal,
                "properties": {
                    "name": name,
                    "postal": postal,
                    "fips": fips,
                    "price": str(p.price_per_gallon) if p else None,
                    "price_date": p.price_date.isoformat() if p else None,
                    "grade": grade.value,
                },
                "geometry": geom_json,
            }
        )
    return {"type": "FeatureCollection", "features": features}
