"""Streamlit Real-Time Weather Analytics Dashboard."""

from __future__ import annotations

from typing import cast

import pandas as pd
import streamlit as st

from src.config import (
    APP_TITLE,
    CACHE_TTL_SECONDS,
    DATA_SOURCE_NAME,
    DATA_SOURCE_URL,
    DEFAULT_CITY,
    DEFAULT_FORECAST_DAYS,
)
from src.data_processing import (
    WeatherDashboardData,
    build_daily_display_dataframe,
    export_forecast_to_csv,
    parse_weather_payload,
)
from src.geocoding import LocationResult, search_cities
from src.utils import (
    CityNotFoundError,
    UnitSystem,
    WeatherAppError,
    convert_temperature,
    format_iso_datetime,
    kmh_to_mph,
    temperature_unit_symbol,
)
from src.visualizations import (
    build_location_map_df,
    create_24h_temperature_chart,
    create_daily_range_chart,
    create_humidity_precip_chart,
)
from src.weather_api import fetch_weather_forecast

_DASHBOARD_CSS = """
<style>
.block-container {
    padding-top: 1.4rem;
    padding-bottom: 2.5rem;
    max-width: 1200px;
}
.hero-card {
    padding: 1.25rem 1.4rem;
    border-radius: 14px;
    border: 1px solid rgba(128, 128, 128, 0.25);
    background: linear-gradient(135deg, rgba(37, 99, 235, 0.08), rgba(14, 165, 233, 0.05));
    margin-bottom: 1rem;
}
.hero-temp {
    font-size: 2.6rem;
    font-weight: 700;
    line-height: 1.1;
}
.hero-sub {
    font-size: 0.95rem;
    opacity: 0.82;
    margin-top: 0.35rem;
}
.forecast-card {
    padding: 0.85rem 0.7rem;
    border-radius: 12px;
    border: 1px solid rgba(128, 128, 128, 0.22);
    text-align: center;
    background: rgba(128, 128, 128, 0.04);
    height: 100%;
}
.forecast-day {
    font-weight: 700;
    font-size: 0.9rem;
}
.forecast-icon {
    font-size: 1.9rem;
    margin: 0.25rem 0;
}
.forecast-cond {
    font-size: 0.8rem;
    opacity: 0.85;
    min-height: 2.1rem;
}
.forecast-temps {
    font-size: 0.95rem;
    font-weight: 600;
    margin-top: 0.25rem;
}
.forecast-meta {
    font-size: 0.76rem;
    opacity: 0.78;
    margin-top: 0.3rem;
}
</style>
"""


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def _cached_city_search(query: str) -> list[LocationResult]:
    """Cache city geocoding lookups to reduce duplicate API calls."""
    return search_cities(query, count=5)


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def _cached_weather_fetch(
    name: str,
    latitude: float,
    longitude: float,
    country: str,
    admin1: str,
    timezone: str,
) -> WeatherDashboardData:
    """Cache Open-Meteo weather payload parsing for `CACHE_TTL_SECONDS`."""
    location = LocationResult(
        name=name,
        latitude=latitude,
        longitude=longitude,
        country=country,
        admin1=admin1,
        timezone=timezone,
    )
    raw_payload = fetch_weather_forecast(
        latitude=latitude,
        longitude=longitude,
        forecast_days=DEFAULT_FORECAST_DAYS,
    )
    return parse_weather_payload(raw_payload, location)


def _format_temp(celsius_value: float | None, unit_system: UnitSystem) -> str:
    converted = convert_temperature(celsius_value, unit_system)
    if converted is None or pd.isna(converted):
        return "N/A"
    return f"{converted:.1f} {temperature_unit_symbol(unit_system)}"


def _format_wind(kmh_value: float | None, unit_system: UnitSystem) -> str:
    if kmh_value is None or pd.isna(kmh_value):
        return "N/A"
    if unit_system == "Fahrenheit":
        return f"{kmh_to_mph(kmh_value):.1f} mph"
    return f"{kmh_value:.1f} km/h"


def _render_sidebar() -> tuple[str, UnitSystem, bool]:
    """Render sidebar search, unit toggle, and refresh controls."""
    with st.sidebar:
        st.header("Location & Controls")
        with st.form("city_search_form", clear_on_submit=False):
            city_input = st.text_input(
                "Search City",
                value=st.session_state.get("city_query", DEFAULT_CITY),
                placeholder="e.g., Mumbai, London, Tokyo, New York",
            )
            search_submitted = st.form_submit_button("Search Weather", use_container_width=True)

        if search_submitted:
            cleaned = city_input.strip()
            if cleaned:
                st.session_state.city_query = cleaned
            else:
                st.warning("Please enter a city name.")

        unit_choice = st.radio(
            "Temperature & Wind Units",
            options=("Celsius", "Fahrenheit"),
            horizontal=True,
            index=0,
        )
        unit_system = cast(UnitSystem, unit_choice)

        st.divider()
        col_refresh, col_auto = st.columns(2)
        with col_refresh:
            if st.button("Refresh Now", use_container_width=True):
                _cached_city_search.clear()
                _cached_weather_fetch.clear()
                st.rerun()
        with col_auto:
            auto_refresh = st.toggle(
                "Auto-refresh",
                value=False,
                help="Automatically refreshes weather data every 5 minutes.",
            )

        st.divider()
        st.caption(
            f"Data Source: [{DATA_SOURCE_NAME}]({DATA_SOURCE_URL})  \n"
            f"API Cache TTL: {CACHE_TTL_SECONDS // 60} minutes (no API key required)."
        )

    active_query = st.session_state.get("city_query", DEFAULT_CITY)
    return active_query, unit_system, auto_refresh


def _render_current_conditions(
    data: WeatherDashboardData,
    unit_system: UnitSystem,
) -> None:
    """Render hero current conditions banner and primary KPI cards."""
    current = data.current
    temp_display = _format_temp(current.temperature_c, unit_system)
    feels_display = _format_temp(current.apparent_temperature_c, unit_system)
    today_row = data.daily_df.iloc[0]

    st.markdown(
        f"""
        <div class="hero-card">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:1rem;">
                <div>
                    <div style="font-size:1.15rem; font-weight:600;">{data.location.display_name}</div>
                    <div class="hero-temp">{current.condition_icon} {temp_display}</div>
                    <div class="hero-sub">{current.condition_label} · Feels like {feels_display}</div>
                </div>
                <div style="text-align:right; font-size:0.9rem; opacity:0.88;">
                    <div><strong>Sunrise:</strong> {today_row['sunrise']} · <strong>Sunset:</strong> {today_row['sunset']}</div>
                    <div><strong>Observation Time:</strong> {format_iso_datetime(current.observation_time)} ({data.timezone_abbreviation or data.timezone})</div>
                    <div><strong>Updated (UTC):</strong> {format_iso_datetime(data.fetched_at_iso)}</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric(
        "Humidity",
        f"{current.humidity_pct:.0f}%" if current.humidity_pct is not None else "N/A",
    )
    col2.metric(
        "Wind",
        _format_wind(current.wind_speed_kmh, unit_system),
        delta=f"Dir: {current.wind_compass}",
        delta_color="off",
    )
    col3.metric(
        "Precipitation",
        f"{current.precipitation_mm:.2f} mm" if current.precipitation_mm is not None else "N/A",
    )
    col4.metric(
        "Pressure",
        f"{current.surface_pressure_hpa:.0f} hPa" if current.surface_pressure_hpa is not None else "N/A",
    )
    col5.metric(
        "24h Range",
        f"{_format_temp(data.summary_24h.min_temp_c, unit_system)} / {_format_temp(data.summary_24h.max_temp_c, unit_system)}",
    )


def _render_daily_cards(
    data: WeatherDashboardData,
    unit_system: UnitSystem,
) -> None:
    """Render 7-day daily weather forecast cards."""
    st.subheader("7-Day Weather Forecast")
    daily = build_daily_display_dataframe(data.daily_df, unit_system)
    unit = temperature_unit_symbol(unit_system)

    cols = st.columns(len(daily))
    for idx, (_, row) in enumerate(daily.iterrows()):
        high_str = f"{row['temp_max_display']:.1f}{unit}" if pd.notna(row["temp_max_display"]) else "N/A"
        low_str = f"{row['temp_min_display']:.1f}{unit}" if pd.notna(row["temp_min_display"]) else "N/A"
        prob_str = f"{row['precip_prob_max_pct']:.0f}%" if pd.notna(row["precip_prob_max_pct"]) else "N/A"
        rain_str = f"{row['precip_sum_mm']:.1f} mm" if pd.notna(row["precip_sum_mm"]) else "N/A"

        with cols[idx]:
            st.markdown(
                f"""
                <div class="forecast-card">
                    <div class="forecast-day">{row['day_label']}</div>
                    <div class="forecast-icon">{row['icon']}</div>
                    <div class="forecast-cond">{row['condition']}</div>
                    <div class="forecast-temps">{high_str} / {low_str}</div>
                    <div class="forecast-meta">💧 {prob_str} ({rain_str})</div>
                    <div class="forecast-meta">🌅 {row['sunrise']} · 🌇 {row['sunset']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def _render_dashboard_body(
    selected_location: LocationResult,
    unit_system: UnitSystem,
) -> None:
    """Fetch weather for selected location and render charts, map, and CSV export."""
    with st.spinner(f"Fetching weather data for {selected_location.display_name}..."):
        dashboard_data = _cached_weather_fetch(
            name=selected_location.name,
            latitude=selected_location.latitude,
            longitude=selected_location.longitude,
            country=selected_location.country,
            admin1=selected_location.admin1,
            timezone=selected_location.timezone,
        )

    _render_current_conditions(dashboard_data, unit_system)

    chart_col1, chart_col2 = st.columns(2)
    with chart_col1:
        st.plotly_chart(
            create_24h_temperature_chart(dashboard_data.hourly_24h_df, unit_system),
            use_container_width=True,
        )
    with chart_col2:
        st.plotly_chart(
            create_humidity_precip_chart(dashboard_data.hourly_24h_df),
            use_container_width=True,
        )

    _render_daily_cards(dashboard_data, unit_system)

    lower_left, lower_right = st.columns([3, 2])
    with lower_left:
        st.plotly_chart(
            create_daily_range_chart(dashboard_data.daily_df, unit_system),
            use_container_width=True,
        )
    with lower_right:
        st.subheader("City Location Map")
        st.map(build_location_map_df(dashboard_data.location), zoom=9)
        st.caption(
            f"Coordinates: {dashboard_data.location.latitude:.4f}, "
            f"{dashboard_data.location.longitude:.4f} · Timezone: {dashboard_data.timezone}"
        )

    export_csv = export_forecast_to_csv(dashboard_data, unit_system)
    safe_city = dashboard_data.location.name.lower().replace(" ", "_")
    st.download_button(
        label="Export 7-Day Forecast as CSV",
        data=export_csv,
        file_name=f"{safe_city}_weather_forecast.csv",
        mime="text/csv",
    )


def main() -> None:
    """Entrypoint for the Streamlit weather dashboard."""
    st.set_page_config(
        page_title=APP_TITLE,
        page_icon="🌦️",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(_DASHBOARD_CSS, unsafe_allow_html=True)

    if "city_query" not in st.session_state:
        st.session_state.city_query = DEFAULT_CITY

    st.title(f"🌦️ {APP_TITLE}")
    st.caption(
        "Live global weather metrics, 24-hour trends, 7-day forecasts, and interactive visualizations."
    )

    city_query, unit_system, auto_refresh = _render_sidebar()

    try:
        matches = _cached_city_search(city_query)
    except CityNotFoundError as exc:
        st.warning(f"{exc} Showing guidance: verify the spelling or try a nearby major city.")
        return
    except WeatherAppError as exc:
        st.error(f"Could not resolve location '{city_query}': {exc}")
        return

    selected_location = matches[0]
    if len(matches) > 1:
        options = {loc.display_name: loc for loc in matches}
        chosen_label = st.selectbox(
            "Multiple matching locations found — select one:",
            options=list(options.keys()),
            index=0,
        )
        selected_location = options[chosen_label]

    def _run_dashboard() -> None:
        try:
            _render_dashboard_body(selected_location, unit_system)
        except WeatherAppError as exc:
            st.error(f"Unable to load weather forecast: {exc}")

    if auto_refresh:
        @st.fragment(run_every=300)
        def _auto_refresh_fragment() -> None:
            _cached_weather_fetch.clear()
            _run_dashboard()

        _auto_refresh_fragment()
    else:
        _run_dashboard()


if __name__ == "__main__":
    main()
