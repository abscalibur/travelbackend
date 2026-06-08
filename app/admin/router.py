from datetime import UTC, datetime, time
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin.schemas import RejectEventRequest
from app.analytics.models import EventInteraction, EventView
from app.auth.dependencies import require_admin
from app.common.enums import EventStatus, InteractionType
from app.common.responses import message_response
from app.core.database import get_db
from app.events.models import Event
from app.events.service import event_card, get_event_or_404
from app.users.models import User

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/events")
async def list_events_for_review(
    status: EventStatus | None = Query(default=EventStatus.PENDING_REVIEW),
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> dict[str, list[dict]]:
    stmt = select(Event).where(Event.deleted_at.is_(None)).order_by(Event.created_at.desc()).limit(200)
    if status is not None:
        stmt = stmt.where(Event.status == status)
    events = (await db.scalars(stmt)).all()
    return {"events": [event_card(event) | {"status": event.status, "created_by_user_id": event.created_by_user_id} for event in events]}


@router.post("/events/{event_id}/approve")
async def approve_event(
    event_id: UUID,
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    event = await get_event_or_404(db, event_id)
    now = datetime.now(UTC)
    event.status = EventStatus.PUBLISHED
    event.approved_by_user_id = admin_user.id
    event.approved_at = now
    event.published_at = now
    event.rejection_reason = None
    await db.commit()
    return message_response("Event approved and published")


@router.post("/events/{event_id}/reject")
async def reject_event(
    event_id: UUID,
    payload: RejectEventRequest,
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    event = await get_event_or_404(db, event_id)
    event.status = EventStatus.REJECTED
    event.approved_by_user_id = admin_user.id
    event.approved_at = None
    event.published_at = None
    event.rejection_reason = payload.reason
    await db.commit()
    return message_response("Event rejected")


@router.post("/events/{event_id}/unpublish")
async def unpublish_event(
    event_id: UUID,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    event = await get_event_or_404(db, event_id)
    event.status = EventStatus.DRAFT
    event.published_at = None
    await db.commit()
    return message_response("Event unpublished")


@router.get("/stats")
async def admin_stats(
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> dict[str, int]:
    today_start = datetime.combine(datetime.now(UTC).date(), time.min, tzinfo=UTC)
    total_events = await db.scalar(select(func.count(Event.id)).where(Event.deleted_at.is_(None)))
    published_events = await db.scalar(select(func.count(Event.id)).where(Event.status == EventStatus.PUBLISHED, Event.deleted_at.is_(None)))
    pending_events = await db.scalar(select(func.count(Event.id)).where(Event.status == EventStatus.PENDING_REVIEW, Event.deleted_at.is_(None)))
    total_users = await db.scalar(select(func.count(User.id)))
    event_views_today = await db.scalar(select(func.count(EventView.id)).where(EventView.viewed_at >= today_start))
    direction_clicks_today = await db.scalar(
        select(func.count(EventInteraction.id)).where(
            EventInteraction.interaction_type == InteractionType.DIRECTION_CLICK,
            EventInteraction.created_at >= today_start,
        )
    )
    favorites_today = await db.scalar(
        select(func.count(EventInteraction.id)).where(
            EventInteraction.interaction_type == InteractionType.FAVORITE,
            EventInteraction.created_at >= today_start,
        )
    )
    return {
        "total_events": total_events or 0,
        "published_events": published_events or 0,
        "pending_events": pending_events or 0,
        "total_users": total_users or 0,
        "event_views_today": event_views_today or 0,
        "direction_clicks_today": direction_clicks_today or 0,
        "favorites_today": favorites_today or 0,
    }
