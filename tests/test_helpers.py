"""
Unit tests for utils/helpers.py — pure functions only (no Earth Engine or
network calls required for these tests, except geocode_location which is
skipped in CI by default since it requires internet access).
"""

import datetime as dt

import pytest

from utils.helpers import (
    InvalidDateRangeError,
    bbox_from_point,
    format_area,
    percentage,
    safe_filename,
    validate_date_range,
)


def test_format_area_square_meters():
    assert format_area(500) == "500.00 m²"


def test_format_area_hectares():
    result = format_area(50_000)  # 5 hectares
    assert "ha" in result


def test_format_area_square_km():
    result = format_area(5_000_000)  # 5 sq km
    assert "km²" in result


def test_percentage_normal():
    assert percentage(25, 100) == 25.0


def test_percentage_zero_whole():
    assert percentage(10, 0) == 0.0


def test_bbox_from_point_shape():
    bbox = bbox_from_point(0.0, 0.0, buffer_km=10)
    assert len(bbox) == 4
    min_lon, min_lat, max_lon, max_lat = bbox
    assert min_lon < max_lon
    assert min_lat < max_lat


def test_validate_date_range_valid():
    start = dt.date(2020, 1, 1)
    end = dt.date(2021, 1, 1)
    # Should not raise
    validate_date_range(start, end)


def test_validate_date_range_invalid_order():
    start = dt.date(2021, 1, 1)
    end = dt.date(2020, 1, 1)
    with pytest.raises(InvalidDateRangeError):
        validate_date_range(start, end)


def test_validate_date_range_before_sentinel2_launch():
    start = dt.date(2010, 1, 1)
    end = dt.date(2020, 1, 1)
    with pytest.raises(InvalidDateRangeError):
        validate_date_range(start, end)


def test_validate_date_range_future_end_date():
    start = dt.date(2020, 1, 1)
    end = dt.date.today() + dt.timedelta(days=10)
    with pytest.raises(InvalidDateRangeError):
        validate_date_range(start, end)


def test_safe_filename_strips_invalid_chars():
    # Slash, question mark, and period are stripped; remaining spaces become underscores.
    result = safe_filename("Amazon Rainforest / Brazil?.pdf")
    assert "/" not in result
    assert "?" not in result
    assert " " not in result
    assert result.startswith("Amazon_Rainforest")
    assert result.endswith("Brazilpdf")
