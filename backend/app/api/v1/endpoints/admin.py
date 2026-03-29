from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_admin
from app.database import get_db
from app.models.approval import AccountApproval
from app.models.audit import AuditLog
from app.models.enums import AccountApprovalStatus
from app.models.user import User
from app.schemas.api import UserPublic

router = APIRouter(prefix="/admin", tags=["admin"])


class ReviewBody(BaseModel):
    notes: str | None = None


@router.get("/users/pending", response_model=list[UserPublic])
async def list_pending(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
) -> list[User]:
    return list(
        (
            await db.scalars(
                select(User).where(User.approval_status == AccountApprovalStatus.pending)
            )
        ).all()
    )


@router.post("/users/{user_id}/approve", response_model=UserPublic)
async def approve_user(
    user_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    admin: Annotated[User, Depends(require_admin)],
    body: ReviewBody | None = None,
) -> User:
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    user.approval_status = AccountApprovalStatus.approved
    user.activated_at = datetime.now(tz=UTC)
    appr = await db.scalar(
        select(AccountApproval)
        .where(AccountApproval.user_id == user_id)
        .order_by(desc(AccountApproval.id))
    )
    if appr:
        appr.status = AccountApprovalStatus.approved
        appr.reviewed_by_id = admin.id
        appr.reviewed_at = datetime.now(tz=UTC)
        appr.notes = body.notes if body else None
    db.add(
        AuditLog(
            actor_user_id=admin.id,
            action="approve_user",
            resource_type="user",
            resource_id=str(user_id),
            details={"notes": body.notes if body else None},
        )
    )
    await db.commit()
    await db.refresh(user)
    return user


@router.post("/users/{user_id}/reject", response_model=UserPublic)
async def reject_user(
    user_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    admin: Annotated[User, Depends(require_admin)],
    body: ReviewBody | None = None,
) -> User:
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    user.approval_status = AccountApprovalStatus.rejected
    user.is_active = False
    appr = await db.scalar(
        select(AccountApproval)
        .where(AccountApproval.user_id == user_id)
        .order_by(desc(AccountApproval.id))
    )
    if appr:
        appr.status = AccountApprovalStatus.rejected
        appr.reviewed_by_id = admin.id
        appr.reviewed_at = datetime.now(tz=UTC)
        appr.notes = body.notes if body else None
    db.add(
        AuditLog(
            actor_user_id=admin.id,
            action="reject_user",
            resource_type="user",
            resource_id=str(user_id),
            details={"notes": body.notes if body else None},
        )
    )
    await db.commit()
    await db.refresh(user)
    return user
