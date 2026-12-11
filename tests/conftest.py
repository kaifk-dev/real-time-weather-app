"""Shared mocked Open-Meteo fixtures matching the verified API schemas."""

from __future__ import annotations

from typing import Any

import pytest

from src.geocoding import LocationResult


@pytest.fixture
def mumbai_location() -> LocationResult:
    return LocationResult(
        name="Mumbai",
        latitude=19.07283,
        longitude=72.88261,
        country="India",
        country_code="IN",
        admin1="Maharashtra",
        timezone="Asia/Kolkata",
        population=12691836,
        elevation=8.0,
    )


@pytest.fixture
def sample_geocoding_payload() -> dict[str, Any]:
    return {
        "results": [
            {
                "id": 1275339,
                "name": "Mumbai",
                "latitude": 19.07283,
                "longitude": 72.88261,
                "elevation": 8.0,
                "country_code": "IN",
                "timezone": "Asia/Kolkata",
                "population": 12691836,
                "country": "India",
                "admin1": "Maharashtra",
            }
        ],
        "generationtime_ms": 0.3,
    }


@pytest.fixture
def sample_weather_payload() -> dict[str, Any]:
    hourly_times = [f"2026-12-11T{h:02d}:00" for h in range(24)] + [
        f"2026-12-12T{h:02d}:00" for h in range(24)
    ]
    n_hours = len(hourly_times)
    daily_dates = [f"2026-12-{11 + d:02d}" for d in range(7)]

    return {
        "latitude": 19.07283,
        "longitude": 72.88261,
        "timezone": "Asia/Kolkata",
        "timezone_abbreviation": "IST",
        "current": {
            "time": "2026-12-11T10:15",
            "interval": 900,
            "temperature_2m": 28.5,
            "relative_humidity_2m": 62,
            "apparent_temperature": 30.2,
            "is_day": 1,
            "precipitation": 0.0,
            "weather_code": 1,
            "wind_speed_10m": 12.4,
            "wind_direction_10m": 315,
            "surface_pressure": 1012.5,
        },
        "hourly": {
            "time": hourly_times,
            "temperature_2m": [25.0 + (i % 10) * 0.5 for i in range(n_hours)],
            "relative_humidity_2m": [60 + (i % 15) for i in range(n_hours)],
            "precipitation_probability": [10 if i % 4 else 40 for i in range(n_hours)],
            "precipitation": [0.0 if i % 4 else 0.4 for i in range(n_hours)],
            "weather_code": [1 for _ in range(n_hours)],
            "wind_speed_10m": [10.0 + (i % 5) for i in range(n_hours)],
        },
        "daily": {
            "time": daily_dates,
            "weather_code": [1, 2, 3, 61, 0, 1, 2],
            "temperature_2m_max": [31.0, 30.5, 29.8, 28.4, 30.2, 31.1, 31.5],
            "temperature_2m_min": [22.5, 22.0, 21.8, 21.0, 21.5, 22.1, 22.4],
            "sunrise": [f"{d}T06:55" for d in daily_dates],
            "sunset": [f"{d}T18:02" for d in daily_dates],
            "precipitation_sum": [0.0, 0.2, 0.5, 6.4, 0.0, 0.0, 0.1],
            "precipitation_probability_max": [10, 20, 35, 80, 5, 10, 15],
            "wind_speed_10m_max": [14.0, 15.2, 16.5, 21.0, 12.8, 13.5, 14.1],
        },
    }
