from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database import get_db
from app.models.provider import SourceProvider
from app.models.user import User
from app.schemas.api import ProviderStatus

router = APIRouter(prefix="/providers", tags=["providers"])


@router.get("/status", response_model=list[ProviderStatus])
async def provider_status(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_user)],
) -> list[SourceProvider]:
    return list((await db.scalars(select(SourceProvider).order_by(SourceProvider.code))).all())
