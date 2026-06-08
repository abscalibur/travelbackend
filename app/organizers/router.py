from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.common.enums import UserRole
from app.core.database import get_db
from app.core.errors import APIError
from app.organizers.models import OrganizerProfile
from app.organizers.schemas import OrganizerProfileCreate, OrganizerProfileCreated, OrganizerProfileOut
from app.users.models import User

router = APIRouter(prefix="/organizer", tags=["organizer"])


@router.post("/profile", response_model=OrganizerProfileCreated)
async def create_profile(
    payload: OrganizerProfileCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> OrganizerProfileCreated:
    existing = await db.scalar(select(OrganizerProfile).where(OrganizerProfile.user_id == current_user.id))
    if existing:
        raise APIError("VALIDATION_ERROR", "Organizer profile already exists", status_code=409)

    profile = OrganizerProfile(user_id=current_user.id, **payload.model_dump())
    if current_user.role == UserRole.USER:
        current_user.role = UserRole.ORGANIZER
    db.add(profile)
    await db.commit()
    await db.refresh(profile)
    return OrganizerProfileCreated(
        id=profile.id,
        message="Organizer profile created successfully",
        is_verified=profile.is_verified,
    )


@router.get("/profile/me", response_model=OrganizerProfileOut)
async def get_my_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> OrganizerProfileOut:
    profile = await db.scalar(select(OrganizerProfile).where(OrganizerProfile.user_id == current_user.id))
    if not profile:
        raise APIError("NOT_FOUND", "Organizer profile not found", status_code=404)
    return OrganizerProfileOut.model_validate(profile)
