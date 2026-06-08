from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.analytics.models import EventInteraction, EventView
from app.analytics.schemas import TrackInteractionRequest, TrackViewRequest
from app.auth.dependencies import get_current_user
from app.common.responses import message_response
from app.core.database import get_db
from app.events.service import ensure_publicly_visible, get_event_or_404
from app.users.models import User

router = APIRouter(prefix="/events", tags=["analytics"])


@router.post("/{event_id}/view")
async def track_event_view(
    event_id: UUID,
    payload: TrackViewRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    event = await get_event_or_404(db, event_id)
    ensure_publicly_visible(event, current_user)
    db.add(EventView(event_id=event_id, user_id=current_user.id, source=payload.source))
    await db.commit()
    return message_response("View tracked")


@router.post("/{event_id}/interactions")
async def track_event_interaction(
    event_id: UUID,
    payload: TrackInteractionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    event = await get_event_or_404(db, event_id)
    ensure_publicly_visible(event, current_user)
    db.add(
        EventInteraction(
            event_id=event_id,
            user_id=current_user.id,
            interaction_type=payload.interaction_type,
            metadata_json=payload.metadata,
        )
    )
    await db.commit()
    return message_response("Interaction tracked")
