"""Unit tests for Plotly figure generation and map DataFrames."""

from src.data_processing import parse_weather_payload
from src.geocoding import LocationResult
from src.visualizations import (
    build_location_map_df,
    create_24h_temperature_chart,
    create_daily_range_chart,
    create_humidity_precip_chart,
)


def test_plotly_charts_and_map_df(
    sample_weather_payload: dict,
    mumbai_location: LocationResult,
) -> None:
    data = parse_weather_payload(sample_weather_payload, mumbai_location)

    temp_fig = create_24h_temperature_chart(data.hourly_24h_df, "Celsius")
    assert len(temp_fig.data) == 1
    assert "24-Hour Temperature Trend" in temp_fig.layout.title.text

    hum_fig = create_humidity_precip_chart(data.hourly_24h_df)
    assert len(hum_fig.data) == 3

    daily_fig = create_daily_range_chart(data.daily_df, "Fahrenheit")
    assert len(daily_fig.data) == 2

    map_df = build_location_map_df(mumbai_location)
    assert list(map_df.columns) == ["lat", "lon", "city"]
    assert len(map_df) == 1
