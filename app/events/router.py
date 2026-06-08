from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.analytics.models import EventInteraction
from app.auth.dependencies import get_current_user
from app.common.enums import EventStatus, InteractionType
from app.common.permissions import ensure_event_manager
from app.common.responses import message_response
from app.common.utils import google_maps_directions_url
from app.core.database import get_db
from app.core.errors import APIError
from app.events.models import Event, ReportedEvent
from app.events.schemas import (
    EventCreate,
    EventSubmitted,
    EventUpdate,
    MapMarkersRequest,
    NearbyEventsRequest,
    ReportEventRequest,
    SearchAreaRequest,
)
from app.events.service import (
    compute_distance,
    create_event,
    ensure_publicly_visible,
    event_card,
    event_detail,
    event_marker,
    events_in_area,
    get_event_or_404,
    map_marker_events,
    nearby_events,
    update_event,
)
from app.users.models import FavoriteEvent, User

router = APIRouter(prefix="/events", tags=["events"])


@router.post("", response_model=EventSubmitted)
async def submit_event(
    payload: EventCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> EventSubmitted:
    event = await create_event(db, payload, current_user)
    message = "Event published" if event.status == EventStatus.PUBLISHED else "Event submitted for review"
    return EventSubmitted(id=event.id, status=event.status, message=message)


@router.post("/nearby")
async def find_nearby_events(
    payload: NearbyEventsRequest,
    _: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    rows, has_more, radius = await nearby_events(
        db=db,
        latitude=payload.latitude,
        longitude=payload.longitude,
        radius_km=payload.radius_km,
        categories=payload.category,
        start_date=payload.start_date,
        end_date=payload.end_date,
        limit=payload.limit,
        offset=payload.offset,
    )
    return {
        "query": {
            "latitude": float(payload.latitude),
            "longitude": float(payload.longitude),
            "radius_km": radius,
        },
        "events": [event_card(event, distance) for event, distance in rows],
        "pagination": {
            "limit": payload.limit,
            "offset": payload.offset,
            "has_more": has_more,
        },
    }


@router.post("/map-markers")
async def map_markers(
    payload: MapMarkersRequest,
    _: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    rows, radius = await map_marker_events(
        db=db,
        latitude=payload.latitude,
        longitude=payload.longitude,
        radius_km=payload.radius_km,
        categories=payload.category,
        target_date=payload.date,
    )
    return {
        "center": {
            "latitude": float(payload.latitude),
            "longitude": float(payload.longitude),
        },
        "radius_km": radius,
        "markers": [event_marker(event, distance) for event, distance in rows],
    }


@router.post("/search-area")
async def search_this_area(
    payload: SearchAreaRequest,
    _: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, list[dict]]:
    events = await events_in_area(db, payload.north_east, payload.south_west, payload.category, payload.date)
    return {"markers": [event_marker(event) for event in events]}


@router.get("/{event_id}")
async def get_event_details(
    event_id: UUID,
    latitude: Decimal | None = Query(default=None, ge=-90, le=90),
    longitude: Decimal | None = Query(default=None, ge=-180, le=180),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    if (latitude is None) != (longitude is None):
        raise APIError("INVALID_LOCATION", "latitude and longitude must be provided together")
    event = await get_event_or_404(db, event_id)
    ensure_publicly_visible(event, current_user)
    distance = await compute_distance(db, event, latitude, longitude)
    return event_detail(event, latitude=float(latitude) if latitude is not None else None, longitude=float(longitude) if longitude is not None else None, distance_meters=distance)


@router.patch("/{event_id}")
async def patch_event(
    event_id: UUID,
    payload: EventUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    event = await get_event_or_404(db, event_id)
    ensure_event_manager(current_user, event)
    await update_event(db, event, payload, current_user)
    return message_response("Event updated successfully")


@router.post("/{event_id}/cancel")
async def cancel_event(
    event_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    event = await get_event_or_404(db, event_id)
    ensure_event_manager(current_user, event)
    event.status = EventStatus.CANCELLED
    await db.commit()
    return message_response("Event cancelled successfully")


@router.delete("/{event_id}")
async def delete_event(
    event_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    event = await get_event_or_404(db, event_id)
    ensure_event_manager(current_user, event)
    event.status = EventStatus.CANCELLED
    event.deleted_at = datetime.now(UTC)
    await db.commit()
    return message_response("Event deleted successfully")


@router.get("/{event_id}/directions")
async def get_directions_url(
    event_id: UUID,
    from_latitude: Decimal | None = Query(default=None, ge=-90, le=90),
    from_longitude: Decimal | None = Query(default=None, ge=-180, le=180),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    if (from_latitude is None) != (from_longitude is None):
        raise APIError("INVALID_LOCATION", "from_latitude and from_longitude must be provided together")
    event = await get_event_or_404(db, event_id)
    ensure_publicly_visible(event, current_user)
    db.add(
        EventInteraction(
            event_id=event.id,
            user_id=current_user.id,
            interaction_type=InteractionType.DIRECTION_CLICK,
            metadata_json={"source": "directions_api"},
        )
    )
    await db.commit()
    return {
        "event_id": event.id,
        "destination": {
            "latitude": float(event.latitude),
            "longitude": float(event.longitude),
            "name": event.venue_name,
        },
        "google_maps_url": google_maps_directions_url(event.latitude, event.longitude, from_latitude, from_longitude),
    }


@router.post("/{event_id}/favorite")
async def add_favorite(
    event_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    event = await get_event_or_404(db, event_id)
    ensure_publicly_visible(event, current_user)
    existing = await db.scalar(select(FavoriteEvent).where(FavoriteEvent.event_id == event_id, FavoriteEvent.user_id == current_user.id))
    if not existing:
        db.add(FavoriteEvent(event_id=event_id, user_id=current_user.id))
        db.add(EventInteraction(event_id=event_id, user_id=current_user.id, interaction_type=InteractionType.FAVORITE))
        await db.commit()
    return message_response("Event added to favorites")


@router.delete("/{event_id}/favorite")
async def remove_favorite(
    event_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    event = await get_event_or_404(db, event_id)
    ensure_publicly_visible(event, current_user)
    await db.execute(delete(FavoriteEvent).where(FavoriteEvent.event_id == event_id, FavoriteEvent.user_id == current_user.id))
    db.add(EventInteraction(event_id=event_id, user_id=current_user.id, interaction_type=InteractionType.UNFAVORITE))
    await db.commit()
    return message_response("Event removed from favorites")


@router.post("/{event_id}/report")
async def report_event(
    event_id: UUID,
    payload: ReportEventRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    event = await get_event_or_404(db, event_id)
    ensure_publicly_visible(event, current_user)
    db.add(ReportedEvent(event_id=event_id, user_id=current_user.id, reason=payload.reason, message=payload.message))
    db.add(
        EventInteraction(
            event_id=event_id,
            user_id=current_user.id,
            interaction_type=InteractionType.REPORT,
            metadata_json={"reason": payload.reason.value},
        )
    )
    await db.commit()
    return message_response("Report submitted")
