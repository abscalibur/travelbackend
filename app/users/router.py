from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth.dependencies import get_current_user
from app.common.responses import message_response
from app.core.database import get_db
from app.events.models import Event
from app.events.service import event_card
from app.users.models import FavoriteEvent, User
from app.users.schemas import UserPublic, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserPublic)
async def get_me(current_user: User = Depends(get_current_user)) -> UserPublic:
    return UserPublic.model_validate(current_user)


@router.patch("/me")
async def update_me(
    payload: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    update_data = payload.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(current_user, key, value)
    await db.commit()
    return message_response("Profile updated successfully")


@router.get("/me/favorites")
async def my_favorites(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, list[dict]]:
    stmt = (
        select(FavoriteEvent)
        .options(selectinload(FavoriteEvent.event))
        .join(Event, Event.id == FavoriteEvent.event_id)
        .where(FavoriteEvent.user_id == current_user.id, Event.deleted_at.is_(None))
        .order_by(FavoriteEvent.created_at.desc())
    )
    favorites = (await db.scalars(stmt)).all()
    return {"events": [event_card(favorite.event) for favorite in favorites]}
