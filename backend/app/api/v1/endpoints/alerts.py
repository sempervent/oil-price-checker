from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_admin
from app.database import get_db
from app.models.alert import AlertEvent, AlertRule
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.api import AlertEventPublic, AlertRuleCreate, AlertRulePublic

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("/rules", response_model=list[AlertRulePublic])
async def list_rules(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
) -> list[AlertRule]:
    if user.role == UserRole.admin:
        return list((await db.scalars(select(AlertRule))).all())
    return list(
        (
            await db.scalars(
                select(AlertRule).where(
                    or_(AlertRule.owner_user_id == user.id, AlertRule.owner_user_id.is_(None))
                )
            )
        ).all()
    )


@router.post("/rules", response_model=AlertRulePublic)
async def create_rule(
    body: AlertRuleCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
) -> AlertRule:
    rule = AlertRule(
        name=body.name,
        rule_type=body.rule_type,
        config=body.config,
        is_enabled=body.is_enabled,
        owner_user_id=user.id,
    )
    db.add(rule)
    await db.commit()
    await db.refresh(rule)
    return rule


@router.delete("/rules/{rule_id}", status_code=204)
async def delete_rule(
    rule_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
) -> None:
    rule = await db.get(AlertRule, rule_id)
    if rule is None:
        raise HTTPException(status_code=404, detail="Not found")
    if user.role != UserRole.admin and rule.owner_user_id not in (None, user.id):
        raise HTTPException(status_code=403, detail="Forbidden")
    await db.execute(delete(AlertRule).where(AlertRule.id == rule_id))
    await db.commit()


@router.get("/events", response_model=list[AlertEventPublic])
async def list_events(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_user)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    unacknowledged_only: bool = Query(default=False),
) -> list[AlertEvent]:
    q = select(AlertEvent).order_by(AlertEvent.triggered_at.desc())
    if unacknowledged_only:
        q = q.where(AlertEvent.acknowledged_at.is_(None))
    q = q.offset((page - 1) * page_size).limit(page_size)
    return list((await db.scalars(q)).all())


@router.patch("/events/{event_id}/acknowledge")
async def acknowledge_alert_event(
    event_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[User, Depends(require_admin)],
) -> dict:
    ev = await db.get(AlertEvent, event_id)
    if ev is None:
        raise HTTPException(status_code=404, detail="Not found")
    ev.acknowledged_at = datetime.now(tz=UTC)
    ev.acknowledged_by_user_id = user.id
    await db.commit()
    return {"id": event_id, "acknowledged": True}


@router.get("/events/count")
async def count_events(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_user)],
) -> dict:
    total = await db.scalar(select(func.count()).select_from(AlertEvent))
    return {"total": int(total or 0)}
