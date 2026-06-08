import re
import unicodedata
from decimal import Decimal
from urllib.parse import quote_plus


def slugify(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_value = normalized.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", ascii_value).strip("-").lower()
    return slug or "event"


def distance_text(distance_meters: float | int | Decimal | None) -> str | None:
    if distance_meters is None:
        return None
    meters = float(distance_meters)
    if meters >= 1000:
        return f"{meters / 1000:.1f} km"
    return f"{round(meters)} m"


def google_maps_search_url(latitude: float | Decimal, longitude: float | Decimal) -> str:
    return f"https://www.google.com/maps/search/?api=1&query={latitude},{longitude}"


def google_maps_directions_url(
    destination_latitude: float | Decimal,
    destination_longitude: float | Decimal,
    origin_latitude: float | None = None,
    origin_longitude: float | None = None,
) -> str:
    destination = quote_plus(f"{destination_latitude},{destination_longitude}")
    url = f"https://www.google.com/maps/dir/?api=1&destination={destination}"
    if origin_latitude is not None and origin_longitude is not None:
        url += f"&origin={quote_plus(f'{origin_latitude},{origin_longitude}')}"
    return url
