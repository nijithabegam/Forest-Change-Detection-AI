"""
helpers.py
==========
Generic, reusable helper functions used across the Forest Change Detection AI
application. These utilities are intentionally kept free of any Earth Engine
or Streamlit dependency so they can be unit-tested in isolation.
"""

from __future__ import annotations

import datetime as _dt
import logging
from typing import Optional, Tuple

from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut, GeocoderServiceError

# ---------------------------------------------------------------------------
# Logging configuration
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("forest_change_detection")


class LocationNotFoundError(Exception):
    """Raised when a location string cannot be geocoded."""


class InvalidDateRangeError(Exception):
    """Raised when the supplied before/after dates are invalid."""


def geocode_location(place_name: str, retries: int = 3) -> Tuple[float, float, str]:
    """
    Convert a human-readable place name into (latitude, longitude, display_name)
    using the free Nominatim (OpenStreetMap) geocoding service via geopy.

    Args:
        place_name: Free-text location query, e.g. "Amazon Rainforest, Brazil".
        retries: Number of retry attempts on timeout.

    Returns:
        Tuple of (latitude, longitude, resolved display name).

    Raises:
        LocationNotFoundError: If the location cannot be resolved after retries.
    """
    if not place_name or not place_name.strip():
        raise LocationNotFoundError("Location query is empty.")

    geolocator = Nominatim(user_agent="forest_change_detection_ai")

    last_exception: Optional[Exception] = None
    for attempt in range(1, retries + 1):
        try:
            location = geolocator.geocode(place_name, timeout=10)
            if location is None:
                raise LocationNotFoundError(
                    f"Could not find any location matching '{place_name}'."
                )
            return location.latitude, location.longitude, location.address
        except (GeocoderTimedOut, GeocoderServiceError) as exc:
            last_exception = exc
            logger.warning("Geocoding attempt %s/%s failed: %s", attempt, retries, exc)

    raise LocationNotFoundError(
        f"Geocoding service unavailable after {retries} attempts: {last_exception}"
    )


def validate_date_range(
    start_date: _dt.date,
    end_date: _dt.date,
    max_range_years: int = 10,
) -> None:
    """
    Validate that a before/after date range is logical and within acceptable bounds.

    Args:
        start_date: The "before" date.
        end_date: The "after" date.
        max_range_years: Maximum allowed span between the two dates.

    Raises:
        InvalidDateRangeError: If validation fails.
    """
    today = _dt.date.today()

    if start_date >= end_date:
        raise InvalidDateRangeError("The 'before' date must be earlier than the 'after' date.")

    if end_date > today:
        raise InvalidDateRangeError("The 'after' date cannot be in the future.")

    if start_date < _dt.date(2015, 6, 23):
        # Sentinel-2 mission launch date (approx. first usable imagery)
        raise InvalidDateRangeError(
            "Sentinel-2 imagery is only available from 2015-06-23 onwards."
        )

    span_days = (end_date - start_date).days
    if span_days > max_range_years * 365:
        raise InvalidDateRangeError(
            f"Date range too large. Please select a range under {max_range_years} years."
        )


def format_area(square_meters: float) -> str:
    """
    Convert an area in square meters into a human-readable string using the
    most appropriate unit (m², hectares, or km²).
    """
    if square_meters < 1_000:
        return f"{square_meters:,.2f} m²"
    hectares = square_meters / 10_000
    if hectares < 100:
        return f"{hectares:,.2f} ha"
    sq_km = square_meters / 1_000_000
    return f"{sq_km:,.2f} km²"


def bbox_from_point(lat: float, lon: float, buffer_km: float = 10.0) -> Tuple[float, float, float, float]:
    """
    Compute a bounding box (min_lon, min_lat, max_lon, max_lat) around a point.

    Args:
        lat: Latitude of center point.
        lon: Longitude of center point.
        buffer_km: Half-width of the box in kilometers.

    Returns:
        Bounding box tuple in (min_lon, min_lat, max_lon, max_lat) order.
    """
    # Rough conversion: 1 degree latitude ~ 111 km
    delta_lat = buffer_km / 111.0
    # Longitude degrees shrink with latitude (cosine correction)
    import math

    delta_lon = buffer_km / (111.0 * max(0.1, abs(math.cos(math.radians(lat)))))

    return (lon - delta_lon, lat - delta_lat, lon + delta_lon, lat + delta_lat)


def safe_filename(text: str) -> str:
    """Sanitize a string so it can be safely used as part of a filename."""
    keep = "-_() "
    return "".join(c for c in text if c.isalnum() or c in keep).strip().replace(" ", "_")


def percentage(part: float, whole: float) -> float:
    """Safely compute a percentage, returning 0.0 if whole is zero."""
    if whole == 0:
        return 0.0
    return (part / whole) * 100.0
