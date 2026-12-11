"""Unit tests for unit conversions, weather codes, and formatting utilities."""

import pytest

from src.config import describe_weather_code
from src.utils import (
    celsius_to_fahrenheit,
    convert_temperature,
    format_iso_datetime,
    format_iso_time,
    kmh_to_mph,
    wind_direction_to_compass,
)


def test_temperature_and_speed_conversions() -> None:
    assert celsius_to_fahrenheit(0.0) == pytest.approx(32.0)
    assert celsius_to_fahrenheit(25.0) == pytest.approx(77.0)
    assert convert_temperature(None, "Fahrenheit") is None
    assert convert_temperature(20.0, "Celsius") == pytest.approx(20.0)
    assert kmh_to_mph(100.0) == pytest.approx(62.1371)


def test_wind_direction_to_compass() -> None:
    assert wind_direction_to_compass(0) == "N"
    assert wind_direction_to_compass(90) == "E"
    assert wind_direction_to_compass(225) == "SW"
    assert wind_direction_to_compass(None) == "N/A"


def test_iso_formatting_and_weather_codes() -> None:
    assert format_iso_time("2026-12-11T06:55") == "06:55"
    assert format_iso_datetime("2026-12-11T06:55:00+00:00") == "2026-12-11 06:55"
    assert describe_weather_code(0, is_day=True).icon == "☀️"
    assert describe_weather_code(0, is_day=False).icon == "🌙"
    assert describe_weather_code(None).label == "Unknown"
