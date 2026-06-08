from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from uuid import UUID

from sqlalchemy import Select, and_, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import EventStatus, UserRole
from app.common.utils import (
    distance_text,
    google_maps_directions_url,
    google_maps_search_url,
    slugify,
)
from app.core.errors import APIError
from app.events.geo import date_range_filter, distance_expression, geography_point, validate_radius
from app.events.models import Event
from app.events.schemas import EventCreate, EventUpdate
from app.users.models import User


async def generate_unique_slug(db: AsyncSession, name: str, exclude_event_id: UUID | None = None) -> str:
    base = slugify(name)
    slug = base
    suffix = 2
    while True:
        stmt = select(Event.id).where(Event.slug == slug)
        if exclude_event_id is not None:
            stmt = stmt.where(Event.id != exclude_event_id)
        if not await db.scalar(stmt):
            return slug
        slug = f"{base}-{suffix}"
        suffix += 1


async def get_event_or_404(db: AsyncSession, event_id: UUID) -> Event:
    event = await db.scalar(select(Event).where(Event.id == event_id, Event.deleted_at.is_(None)))
    if not event:
        raise APIError("EVENT_NOT_FOUND", "Event not found", status_code=404)
    return event


def ensure_publicly_visible(event: Event, current_user: User) -> None:
    if current_user.role == UserRole.ADMIN or event.created_by_user_id == current_user.id:
        return
    if event.status != EventStatus.PUBLISHED or event.end_at < datetime.now(UTC):
        raise APIError("EVENT_NOT_PUBLISHED", "Event is not visible", status_code=403)


async def create_event(db: AsyncSession, payload: EventCreate, current_user: User) -> Event:
    now = datetime.now(UTC)
    status = EventStatus.PENDING_REVIEW
    approved_at = None
    approved_by_user_id = None
    published_at = None
    if current_user.role == UserRole.ADMIN:
        status = EventStatus.PUBLISHED
        approved_at = now
        approved_by_user_id = current_user.id
        published_at = now

    event = Event(
        name=payload.name,
        slug=await generate_unique_slug(db, payload.name),
        description=payload.description,
        short_description=payload.short_description,
        category=payload.category,
        status=status,
        start_at=payload.start_at,
        end_at=payload.end_at,
        timezone=payload.timezone,
        poster_url=payload.poster_url,
        thumbnail_url=payload.thumbnail_url,
        organizer_id=current_user.id,
        venue_name=payload.venue_name,
        address_line=payload.address_line,
        city=payload.city,
        state=payload.state,
        country=payload.country,
        postal_code=payload.postal_code,
        latitude=payload.latitude,
        longitude=payload.longitude,
        geo_point=geography_point(payload.latitude, payload.longitude),
        google_place_id=payload.google_place_id,
        external_maps_url=payload.external_maps_url,
        entry_fee=payload.entry_fee,
        currency=payload.currency,
        min_age=payload.min_age,
        capacity=payload.capacity,
        tags=payload.tags,
        created_by_user_id=current_user.id,
        approved_by_user_id=approved_by_user_id,
        approved_at=approved_at,
        published_at=published_at,
    )
    db.add(event)
    await db.commit()
    await db.refresh(event)
    return event


async def update_event(db: AsyncSession, event: Event, payload: EventUpdate, current_user: User) -> Event:
    update_data = payload.model_dump(exclude_unset=True)
    new_start = update_data.get("start_at", event.start_at)
    new_end = update_data.get("end_at", event.end_at)
    if new_start >= new_end:
        raise APIError("VALIDATION_ERROR", "start_at must be before end_at", status_code=422)

    for key, value in update_data.items():
        setattr(event, key, value)

    if "name" in update_data:
        event.slug = await generate_unique_slug(db, payload.name or event.name, exclude_event_id=event.id)

    if "latitude" in update_data or "longitude" in update_data:
        event.geo_point = geography_point(event.latitude, event.longitude)

    if current_user.role != UserRole.ADMIN and event.status == EventStatus.PUBLISHED:
        event.status = EventStatus.PENDING_REVIEW
        event.approved_by_user_id = None
        event.approved_at = None
        event.published_at = None

    await db.commit()
    await db.refresh(event)
    return event


def public_event_filters() -> list:
    return [
        Event.status == EventStatus.PUBLISHED,
        Event.end_at >= datetime.now(UTC),
        Event.deleted_at.is_(None),
    ]


def apply_category_filter(stmt: Select, categories: list | None) -> Select:
    if categories:
        stmt = stmt.where(Event.category.in_(categories))
    return stmt


def apply_date_filters(stmt: Select, start_date: date | None, end_date: date | None) -> Select:
    if start_date:
        start_dt = datetime.combine(start_date, time.min, tzinfo=UTC)
        stmt = stmt.where(Event.start_at >= start_dt)
    if end_date:
        end_dt = datetime.combine(end_date + timedelta(days=1), time.min, tzinfo=UTC)
        stmt = stmt.where(Event.start_at < end_dt)
    return stmt


async def nearby_events(
    db: AsyncSession,
    latitude: Decimal,
    longitude: Decimal,
    radius_km: Decimal | None,
    categories: list | None,
    start_date: date | None,
    end_date: date | None,
    limit: int,
    offset: int,
) -> tuple[list[tuple[Event, float]], bool, float]:
    radius = validate_radius(radius_km)
    distance = distance_expression(latitude, longitude).label("distance_meters")
    point = geography_point(latitude, longitude)
    stmt = (
        select(Event, distance)
        .where(*public_event_filters())
        .where(func.ST_DWithin(Event.geo_point, point, radius * 1000))
        .order_by(desc(Event.is_featured), desc(Event.priority_score), distance)
        .limit(limit + 1)
        .offset(offset)
    )
    stmt = apply_category_filter(stmt, categories)
    stmt = apply_date_filters(stmt, start_date, end_date)
    rows = (await db.execute(stmt)).all()
    has_more = len(rows) > limit
    return [(row[0], float(row[1])) for row in rows[:limit]], has_more, radius


async def map_marker_events(
    db: AsyncSession,
    latitude: Decimal,
    longitude: Decimal,
    radius_km: Decimal | None,
    categories: list | None,
    target_date: date | None,
) -> tuple[list[tuple[Event, float]], float]:
    radius = validate_radius(radius_km)
    distance = distance_expression(latitude, longitude).label("distance_meters")
    point = geography_point(latitude, longitude)
    stmt = (
        select(Event, distance)
        .where(*public_event_filters())
        .where(func.ST_DWithin(Event.geo_point, point, radius * 1000))
        .order_by(desc(Event.is_featured), desc(Event.priority_score), distance)
        .limit(200)
    )
    stmt = apply_category_filter(stmt, categories)
    filter_expr = date_range_filter(Event.start_at, target_date)
    if filter_expr is not None:
        stmt = stmt.where(filter_expr)
    rows = (await db.execute(stmt)).all()
    return [(row[0], float(row[1])) for row in rows], radius


async def events_in_area(db: AsyncSession, north_east, south_west, categories: list | None, target_date: date | None) -> list[Event]:
    stmt = (
        select(Event)
        .where(*public_event_filters())
        .where(Event.latitude <= north_east.latitude)
        .where(Event.latitude >= south_west.latitude)
        .where(Event.longitude <= north_east.longitude)
        .where(Event.longitude >= south_west.longitude)
        .order_by(desc(Event.is_featured), desc(Event.priority_score), Event.start_at)
        .limit(200)
    )
    stmt = apply_category_filter(stmt, categories)
    filter_expr = date_range_filter(Event.start_at, target_date)
    if filter_expr is not None:
        stmt = stmt.where(filter_expr)
    return list((await db.scalars(stmt)).all())


def event_card(event: Event, distance_meters: float | None = None) -> dict:
    return {
        "id": event.id,
        "name": event.name,
        "short_description": event.short_description,
        "category": event.category,
        "poster_url": event.poster_url,
        "thumbnail_url": event.thumbnail_url,
        "venue_name": event.venue_name,
        "address_line": event.address_line,
        "city": event.city,
        "latitude": float(event.latitude),
        "longitude": float(event.longitude),
        "distance_meters": round(distance_meters) if distance_meters is not None else None,
        "distance_text": distance_text(distance_meters),
        "start_at": event.start_at,
        "end_at": event.end_at,
        "maps_url": event.external_maps_url or google_maps_search_url(event.latitude, event.longitude),
    }


def event_marker(event: Event, distance_meters: float | None = None) -> dict:
    return {
        "id": event.id,
        "type": "event",
        "title": event.name,
        "latitude": float(event.latitude),
        "longitude": float(event.longitude),
        "category": event.category,
        "thumbnail_url": event.thumbnail_url,
        "distance_meters": round(distance_meters) if distance_meters is not None else None,
        "distance_text": distance_text(distance_meters),
        "start_at": event.start_at,
    }


def event_detail(event: Event, latitude: float | None = None, longitude: float | None = None, distance_meters: float | None = None) -> dict:
    directions_url = google_maps_directions_url(event.latitude, event.longitude, latitude, longitude)
    return {
        "id": event.id,
        "name": event.name,
        "description": event.description,
        "short_description": event.short_description,
        "category": event.category,
        "status": event.status,
        "poster_url": event.poster_url,
        "thumbnail_url": event.thumbnail_url,
        "venue": {
            "name": event.venue_name,
            "address_line": event.address_line,
            "city": event.city,
            "state": event.state,
            "country": event.country,
            "latitude": float(event.latitude),
            "longitude": float(event.longitude),
        },
        "timing": {
            "start_at": event.start_at,
            "end_at": event.end_at,
            "timezone": event.timezone,
        },
        "pricing": {
            "entry_fee": float(event.entry_fee) if event.entry_fee is not None else None,
            "currency": event.currency,
        },
        "distance": {
            "meters": round(distance_meters) if distance_meters is not None else None,
            "text": distance_text(distance_meters),
        },
        "links": {
            "directions": directions_url,
            "share": f"https://yourapp.com/events/{event.slug}",
        },
    }


async def compute_distance(db: AsyncSession, event: Event, latitude: float | Decimal | None, longitude: float | Decimal | None) -> float | None:
    if latitude is None or longitude is None:
        return None
    distance = await db.scalar(select(distance_expression(latitude, longitude)).where(Event.id == event.id))
    return float(distance) if distance is not None else None
