from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from typing import Any

from geoalchemy2 import Geography
from sqlalchemy import and_, func

from app.core.config import settings
from app.core.errors import APIError
from app.events.models import Event


def validate_radius(radius_km: Decimal | float | None) -> float:
    radius = float(radius_km if radius_km is not None else settings.default_radius_km)
    if radius <= 0 or radius > settings.max_radius_km:
        raise APIError("INVALID_RADIUS", f"radius_km must be between 0 and {settings.max_radius_km}")
    return radius


def geography_point(latitude: Decimal | float, longitude: Decimal | float) -> Any:
    return func.ST_SetSRID(func.ST_MakePoint(float(longitude), float(latitude)), 4326).cast(
        Geography(geometry_type="POINT", srid=4326)
    )


def distance_expression(latitude: Decimal | float, longitude: Decimal | float) -> Any:
    return func.ST_Distance(Event.geo_point, geography_point(latitude, longitude))


def date_range_filter(field: Any, target_date: date | None) -> Any | None:
    if target_date is None:
        return None
    start = datetime.combine(target_date, time.min, tzinfo=UTC)
    end = start + timedelta(days=1)
    return and_(field >= start, field < end)
