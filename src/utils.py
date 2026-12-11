"""Shared exceptions, logging setup, unit conversions, and formatting helpers."""

from __future__ import annotations

from datetime import datetime, timezone
import logging
import sys
from typing import Literal

UnitSystem = Literal["Celsius", "Fahrenheit"]


class WeatherAppError(Exception):
    """Base exception for all weather application errors."""


class GeocodingError(WeatherAppError):
    """Raised when geocoding fails due to network or API errors."""


class CityNotFoundError(GeocodingError):
    """Raised when a city query yields no matching locations."""


class WeatherAPIError(WeatherAppError):
    """Raised when the weather forecast API fails or returns invalid data."""


class RateLimitError(WeatherAppError):
    """Raised when an upstream API responds with HTTP 429."""


class InvalidResponseError(WeatherAppError):
    """Raised when an API payload is missing required fields."""


def get_logger(name: str) -> logging.Logger:
    """Return a configured stream logger for the weather app."""
    logger_name = name if name.startswith("weather_app") else f"weather_app.{name}"
    logger = logging.getLogger(logger_name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)-8s | %(name)s | %(message)s")
        )
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger


def celsius_to_fahrenheit(celsius: float) -> float:
    """Convert temperature from degrees Celsius to degrees Fahrenheit."""
    return (celsius * 9.0 / 5.0) + 32.0


def kmh_to_mph(kmh: float) -> float:
    """Convert wind speed from km/h to mph."""
    return kmh * 0.621371


def convert_temperature(celsius: float | None, unit_system: UnitSystem) -> float | None:
    """Convert a Celsius reading to the target unit system, preserving None."""
    if celsius is None:
        return None
    if unit_system == "Fahrenheit":
        return celsius_to_fahrenheit(celsius)
    return float(celsius)


def temperature_unit_symbol(unit_system: UnitSystem) -> str:
    """Return the display symbol for the active temperature unit."""
    return "°F" if unit_system == "Fahrenheit" else "°C"


def wind_direction_to_compass(degrees: float | int | None) -> str:
    """Convert wind bearing in degrees (0-360) to a 16-point compass label."""
    if degrees is None:
        return "N/A"
    try:
        normalized = float(degrees) % 360.0
    except (TypeError, ValueError):
        return "N/A"
    directions = (
        "N", "NNE", "NE", "ENE",
        "E", "ESE", "SE", "SSE",
        "S", "SSW", "SW", "WSW",
        "W", "WNW", "NW", "NNW",
    )
    index = int((normalized + 11.25) // 22.5) % 16
    return directions[index]


def format_iso_time(iso_str: str | None) -> str:
    """Extract `HH:MM` from an ISO-8601 datetime string."""
    if not iso_str:
        return "N/A"
    try:
        return datetime.fromisoformat(iso_str).strftime("%H:%M")
    except ValueError:
        return str(iso_str)


def format_iso_datetime(iso_str: str | None) -> str:
    """Format an ISO-8601 timestamp into a readable `YYYY-MM-DD HH:MM` label."""
    if not iso_str:
        return "N/A"
    try:
        return datetime.fromisoformat(iso_str).strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return str(iso_str)


def current_utc_iso() -> str:
    """Return the current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")
