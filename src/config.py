"""Central configuration, API endpoints, and WMO weather condition mappings."""

from __future__ import annotations

from dataclasses import dataclass

APP_TITLE = "Real-Time Weather Analytics"
DEFAULT_CITY = "Mumbai"
DATA_SOURCE_NAME = "Open-Meteo Weather & Geocoding API"
DATA_SOURCE_URL = "https://open-meteo.com/"

GEOCODING_API_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_API_URL = "https://api.open-meteo.com/v1/forecast"

REQUEST_TIMEOUT_SECONDS = 12.0
CACHE_TTL_SECONDS = 600
DEFAULT_FORECAST_DAYS = 7
HOURLY_WINDOW_HOURS = 24


@dataclass(frozen=True)
class WeatherCondition:
    """Human-readable label and icon for a WMO weather code."""

    label: str
    icon: str


WMO_WEATHER_CODES: dict[int, WeatherCondition] = {
    0: WeatherCondition("Clear Sky", "☀️"),
    1: WeatherCondition("Mainly Clear", "🌤️"),
    2: WeatherCondition("Partly Cloudy", "⛅"),
    3: WeatherCondition("Overcast", "☁️"),
    45: WeatherCondition("Fog", "🌫️"),
    48: WeatherCondition("Depositing Rime Fog", "🌫️"),
    51: WeatherCondition("Light Drizzle", "🌦️"),
    53: WeatherCondition("Moderate Drizzle", "🌦️"),
    55: WeatherCondition("Dense Drizzle", "🌧️"),
    56: WeatherCondition("Light Freezing Drizzle", "🌧️"),
    57: WeatherCondition("Dense Freezing Drizzle", "🌧️"),
    61: WeatherCondition("Slight Rain", "🌦️"),
    63: WeatherCondition("Moderate Rain", "🌧️"),
    65: WeatherCondition("Heavy Rain", "🌧️"),
    66: WeatherCondition("Light Freezing Rain", "🌨️"),
    67: WeatherCondition("Heavy Freezing Rain", "🌨️"),
    71: WeatherCondition("Slight Snowfall", "🌨️"),
    73: WeatherCondition("Moderate Snowfall", "❄️"),
    75: WeatherCondition("Heavy Snowfall", "❄️"),
    77: WeatherCondition("Snow Grains", "❄️"),
    80: WeatherCondition("Slight Rain Showers", "🌦️"),
    81: WeatherCondition("Moderate Rain Showers", "🌧️"),
    82: WeatherCondition("Violent Rain Showers", "⛈️"),
    85: WeatherCondition("Slight Snow Showers", "🌨️"),
    86: WeatherCondition("Heavy Snow Showers", "❄️"),
    95: WeatherCondition("Thunderstorm", "⛈️"),
    96: WeatherCondition("Thunderstorm with Slight Hail", "⛈️"),
    99: WeatherCondition("Thunderstorm with Heavy Hail", "⛈️"),
}


def describe_weather_code(code: int | float | None, is_day: int | bool = 1) -> WeatherCondition:
    """Map an Open-Meteo WMO weather code to a label and emoji icon."""
    if code is None:
        return WeatherCondition("Unknown", "🌡️")
    try:
        numeric_code = int(code)
    except (TypeError, ValueError):
        return WeatherCondition("Unknown", "🌡️")

    condition = WMO_WEATHER_CODES.get(numeric_code)
    if condition is None:
        return WeatherCondition(f"Code {numeric_code}", "🌡️")

    # Use moon icon for clear/mainly-clear nighttime conditions
    if not bool(is_day) and numeric_code in {0, 1}:
        return WeatherCondition(condition.label, "🌙")
    return condition
