"""UI smoke tests for app.py using Streamlit AppTest with mocked API calls."""

from pathlib import Path
from unittest.mock import patch

import streamlit as st
from streamlit.testing.v1 import AppTest

from src.geocoding import LocationResult
from src.utils import CityNotFoundError

APP_PATH = Path(__file__).resolve().parent.parent / "app.py"


def test_app_renders_default_mumbai_and_switches_units(
    mumbai_location: LocationResult,
    sample_weather_payload: dict,
) -> None:
    st.cache_data.clear()
    with (
        patch("src.geocoding.search_cities", return_value=[mumbai_location]),
        patch("src.weather_api.fetch_weather_forecast", return_value=sample_weather_payload),
    ):
        at = AppTest.from_file(str(APP_PATH), default_timeout=20)
        at.run()
        assert not at.exception
        assert any(metric.label == "Humidity" for metric in at.metric)

        # Toggle to Fahrenheit
        unit_radios = [r for r in at.sidebar.radio if "Units" in r.label]
        assert unit_radios
        unit_radios[0].set_value("Fahrenheit").run()
        assert not at.exception


def test_app_handles_invalid_city_gracefully() -> None:
    st.cache_data.clear()
    with patch(
        "src.geocoding.search_cities",
        side_effect=CityNotFoundError("No matching city found for 'XyzNope'."),
    ):
        at = AppTest.from_file(str(APP_PATH), default_timeout=20)
        at.run()
        assert not at.exception
        assert any("No matching city found" in w.value for w in at.warning)


def test_app_handles_multiple_city_matches(
    mumbai_location: LocationResult,
    sample_weather_payload: dict,
) -> None:
    st.cache_data.clear()
    london_uk = LocationResult(
        name="London",
        latitude=51.50853,
        longitude=-0.12574,
        country="United Kingdom",
        admin1="England",
        timezone="Europe/London",
    )
    london_ca = LocationResult(
        name="London",
        latitude=42.98339,
        longitude=-81.23304,
        country="Canada",
        admin1="Ontario",
        timezone="America/Toronto",
    )
    with (
        patch("src.geocoding.search_cities", return_value=[london_uk, london_ca]),
        patch("src.weather_api.fetch_weather_forecast", return_value=sample_weather_payload),
    ):
        at = AppTest.from_file(str(APP_PATH), default_timeout=20)
        at.run()
        assert not at.exception
        assert len(at.selectbox) == 1
        assert "London, England, United Kingdom" in at.selectbox[0].options
