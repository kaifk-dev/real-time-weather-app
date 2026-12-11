"""Unit tests for weather data parsing, transformations, and CSV export."""

import copy

import pytest

from src.data_processing import (
    build_daily_display_dataframe,
    build_hourly_display_dataframe,
    export_forecast_to_csv,
    parse_weather_payload,
)
from src.geocoding import LocationResult


def test_parse_weather_payload_shapes_and_rolling_24h(
    sample_weather_payload: dict,
    mumbai_location: LocationResult,
) -> None:
    data = parse_weather_payload(
        sample_weather_payload,
        mumbai_location,
        fetched_at_iso="2026-12-11T10:16:00+00:00",
    )

    assert data.location.name == "Mumbai"
    assert data.current.temperature_c == pytest.approx(28.5)
    assert data.current.wind_compass == "NW"
    assert len(data.hourly_24h_df) == 24
    assert data.hourly_24h_df.iloc[0]["time"].hour == 10
    assert len(data.daily_df) == 7
    assert data.daily_df.iloc[0]["sunrise"] == "06:55"
    assert data.summary_24h.total_precip_mm > 0


def test_parse_handles_missing_current_fields(
    sample_weather_payload: dict,
    mumbai_location: LocationResult,
) -> None:
    payload = copy.deepcopy(sample_weather_payload)
    payload["current"]["surface_pressure"] = None
    payload["current"]["weather_code"] = None

    data = parse_weather_payload(payload, mumbai_location)
    assert data.current.surface_pressure_hpa is None
    assert data.current.condition_label == "Unknown"


def test_fahrenheit_conversion_and_csv_export(
    sample_weather_payload: dict,
    mumbai_location: LocationResult,
) -> None:
    data = parse_weather_payload(sample_weather_payload, mumbai_location)

    daily_f = build_daily_display_dataframe(data.daily_df, "Fahrenheit")
    hourly_f = build_hourly_display_dataframe(data.hourly_24h_df, "Fahrenheit")
    assert daily_f.iloc[0]["temp_max_display"] == pytest.approx(87.8)
    assert hourly_f.iloc[0]["temp_display"] > 70.0

    csv_text = export_forecast_to_csv(data, "Fahrenheit")
    assert "Temp Max (F)" in csv_text
    assert "Mumbai, Maharashtra, India" in csv_text
    assert len(csv_text.strip().splitlines()) == 8
