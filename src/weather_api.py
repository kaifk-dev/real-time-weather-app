"""Open-Meteo Weather Forecast API client."""

from __future__ import annotations

from typing import Any

import httpx

from src.config import (
    DEFAULT_FORECAST_DAYS,
    REQUEST_TIMEOUT_SECONDS,
    WEATHER_API_URL,
)
from src.utils import (
    InvalidResponseError,
    RateLimitError,
    WeatherAPIError,
    get_logger,
)

logger = get_logger("weather_api")

CURRENT_FIELDS = (
    "temperature_2m",
    "relative_humidity_2m",
    "apparent_temperature",
    "is_day",
    "precipitation",
    "weather_code",
    "wind_speed_10m",
    "wind_direction_10m",
    "surface_pressure",
)

HOURLY_FIELDS = (
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation_probability",
    "precipitation",
    "weather_code",
    "wind_speed_10m",
)

DAILY_FIELDS = (
    "weather_code",
    "temperature_2m_max",
    "temperature_2m_min",
    "sunrise",
    "sunset",
    "precipitation_sum",
    "precipitation_probability_max",
    "wind_speed_10m_max",
)


def fetch_weather_forecast(
    latitude: float,
    longitude: float,
    forecast_days: int = DEFAULT_FORECAST_DAYS,
    client: httpx.Client | None = None,
    timeout: float = REQUEST_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Fetch current conditions, hourly forecast, and 7-day daily forecast from Open-Meteo."""
    params = {
        "latitude": round(float(latitude), 5),
        "longitude": round(float(longitude), 5),
        "current": ",".join(CURRENT_FIELDS),
        "hourly": ",".join(HOURLY_FIELDS),
        "daily": ",".join(DAILY_FIELDS),
        "timezone": "auto",
        "forecast_days": max(1, min(int(forecast_days), 16)),
    }

    try:
        if client is not None:
            response = client.get(WEATHER_API_URL, params=params, timeout=timeout)
        else:
            with httpx.Client(timeout=timeout) as http_client:
                response = http_client.get(WEATHER_API_URL, params=params)
    except httpx.TimeoutException as exc:
        logger.warning("Weather API request timed out for (%.4f, %.4f).", latitude, longitude)
        raise WeatherAPIError("Weather data request timed out. Please try again.") from exc
    except httpx.HTTPError as exc:
        logger.warning("Weather API transport error: %s", exc.__class__.__name__)
        raise WeatherAPIError("Network error while contacting the Open-Meteo API.") from exc

    if response.status_code == 429:
        logger.warning("Weather API rate limit encountered.")
        raise RateLimitError("Weather service rate limit reached. Please retry shortly.")
    if response.status_code >= 400:
        logger.warning("Weather API returned HTTP %d.", response.status_code)
        raise WeatherAPIError(f"Weather service returned HTTP {response.status_code}.")

    try:
        payload = response.json()
    except ValueError as exc:
        raise InvalidResponseError("Weather service returned invalid JSON.") from exc

    if not isinstance(payload, dict):
        raise InvalidResponseError("Weather response payload is not a JSON object.")

    if payload.get("error"):
        reason = payload.get("reason", "Unknown upstream error.")
        raise WeatherAPIError(f"Weather API error: {reason}")

    required_sections = ("current", "hourly", "daily")
    missing = [section for section in required_sections if not isinstance(payload.get(section), dict)]
    if missing:
        raise InvalidResponseError(
            f"Weather response is missing required sections: {', '.join(missing)}."
        )

    return payload
