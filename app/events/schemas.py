from __future__ import annotations

from datetime import date as dt_date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from app.common.enums import EventCategory, EventStatus, ReportReason


class EventCreate(BaseModel):
    name: str = Field(min_length=3, max_length=120)
    description: str = Field(min_length=20, max_length=5000)
    short_description: str | None = Field(default=None, max_length=255)
    category: EventCategory
    start_at: datetime
    end_at: datetime
    timezone: str = Field(min_length=1, max_length=80)
    poster_url: str = Field(min_length=1, max_length=2048)
    thumbnail_url: str | None = Field(default=None, max_length=2048)
    venue_name: str = Field(min_length=1, max_length=255)
    address_line: str = Field(min_length=1, max_length=1000)
    city: str = Field(min_length=1, max_length=120)
    state: str | None = Field(default=None, max_length=120)
    country: str = Field(min_length=1, max_length=120)
    postal_code: str | None = Field(default=None, max_length=40)
    latitude: Decimal = Field(ge=-90, le=90)
    longitude: Decimal = Field(ge=-180, le=180)
    google_place_id: str | None = Field(default=None, max_length=255)
    external_maps_url: str | None = Field(default=None, max_length=2048)
    entry_fee: Decimal | None = Field(default=None, ge=0)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    min_age: int | None = Field(default=None, ge=0, le=100)
    capacity: int | None = Field(default=None, ge=1)
    tags: list[str] | None = None

    @model_validator(mode="after")
    def validate_timing(self) -> "EventCreate":
        if self.start_at >= self.end_at:
            raise ValueError("start_at must be before end_at")
        return self


class EventUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=3, max_length=120)
    description: str | None = Field(default=None, min_length=20, max_length=5000)
    short_description: str | None = Field(default=None, max_length=255)
    category: EventCategory | None = None
    start_at: datetime | None = None
    end_at: datetime | None = None
    timezone: str | None = Field(default=None, min_length=1, max_length=80)
    poster_url: str | None = Field(default=None, min_length=1, max_length=2048)
    thumbnail_url: str | None = Field(default=None, max_length=2048)
    venue_name: str | None = Field(default=None, min_length=1, max_length=255)
    address_line: str | None = Field(default=None, min_length=1, max_length=1000)
    city: str | None = Field(default=None, min_length=1, max_length=120)
    state: str | None = Field(default=None, max_length=120)
    country: str | None = Field(default=None, min_length=1, max_length=120)
    postal_code: str | None = Field(default=None, max_length=40)
    latitude: Decimal | None = Field(default=None, ge=-90, le=90)
    longitude: Decimal | None = Field(default=None, ge=-180, le=180)
    google_place_id: str | None = Field(default=None, max_length=255)
    external_maps_url: str | None = Field(default=None, max_length=2048)
    entry_fee: Decimal | None = Field(default=None, ge=0)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    min_age: int | None = Field(default=None, ge=0, le=100)
    capacity: int | None = Field(default=None, ge=1)
    tags: list[str] | None = None


class EventSubmitted(BaseModel):
    id: UUID
    status: EventStatus
    message: str


class NearbyEventsRequest(BaseModel):
    latitude: Decimal = Field(ge=-90, le=90)
    longitude: Decimal = Field(ge=-180, le=180)
    radius_km: Decimal | None = Field(default=None, gt=0)
    category: list[EventCategory] | None = None
    start_date: dt_date | None = None
    end_date: dt_date | None = None
    limit: int = Field(default=50, ge=1, le=100)
    offset: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def validate_dates(self) -> "NearbyEventsRequest":
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValueError("start_date must be before or equal to end_date")
        return self


class MapMarkersRequest(BaseModel):
    latitude: Decimal = Field(ge=-90, le=90)
    longitude: Decimal = Field(ge=-180, le=180)
    radius_km: Decimal | None = Field(default=None, gt=0)
    category: list[EventCategory] | None = None
    date: dt_date | None = None


class GeoCoordinate(BaseModel):
    latitude: Decimal = Field(ge=-90, le=90)
    longitude: Decimal = Field(ge=-180, le=180)


class SearchAreaRequest(BaseModel):
    north_east: GeoCoordinate
    south_west: GeoCoordinate
    category: list[EventCategory] | None = None
    date: dt_date | None = None


class ReportEventRequest(BaseModel):
    reason: ReportReason
    message: str | None = Field(default=None, max_length=2000)
