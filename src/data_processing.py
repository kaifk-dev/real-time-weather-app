"""Weather payload normalization, DataFrame construction, unit conversion, and CSV export."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from src.config import DATA_SOURCE_NAME, HOURLY_WINDOW_HOURS, describe_weather_code
from src.geocoding import LocationResult
from src.utils import (
    InvalidResponseError,
    UnitSystem,
    celsius_to_fahrenheit,
    current_utc_iso,
    format_iso_time,
    kmh_to_mph,
    wind_direction_to_compass,
)


@dataclass(frozen=True)
class CurrentWeather:
    """Normalized current weather observation in metric base units."""

    observation_time: str
    temperature_c: float | None
    apparent_temperature_c: float | None
    humidity_pct: float | None
    precipitation_mm: float | None
    wind_speed_kmh: float | None
    wind_direction_deg: float | None
    surface_pressure_hpa: float | None
    weather_code: int | None
    is_day: bool
    condition_label: str
    condition_icon: str

    @property
    def wind_compass(self) -> str:
        """Compass direction derived from wind bearing degrees."""
        return wind_direction_to_compass(self.wind_direction_deg)


@dataclass(frozen=True)
class ForecastSummary:
    """Summary metrics computed over the next 24 hours."""

    min_temp_c: float | None
    max_temp_c: float | None
    avg_temp_c: float | None
    avg_humidity_pct: float | None
    total_precip_mm: float


@dataclass(frozen=True)
class WeatherDashboardData:
    """Complete structured payload consumed by the Streamlit UI and charts."""

    location: LocationResult
    current: CurrentWeather
    hourly_24h_df: pd.DataFrame
    hourly_full_df: pd.DataFrame
    daily_df: pd.DataFrame
    summary_24h: ForecastSummary
    timezone: str
    timezone_abbreviation: str
    fetched_at_iso: str
    source_name: str = DATA_SOURCE_NAME


def _safe_float(value: Any) -> float | None:
    """Convert numeric values to float, returning None for missing or invalid entries."""
    if value is None or pd.isna(value):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _safe_int(value: Any) -> int | None:
    """Convert numeric values to int, returning None for missing or invalid entries."""
    if value is None or pd.isna(value):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _build_hourly_dataframe(hourly_raw: dict[str, Any]) -> pd.DataFrame:
    """Parse Open-Meteo `hourly` arrays into a typed, sorted DataFrame."""
    times = hourly_raw.get("time")
    if not isinstance(times, list) or not times:
        raise InvalidResponseError("Hourly forecast payload contains no timestamps.")

    length = len(times)

    def _col(key: str) -> pd.Series:
        values = hourly_raw.get(key)
        if not isinstance(values, list) or len(values) != length:
            return pd.Series([np.nan] * length, dtype="float64")
        return pd.to_numeric(pd.Series(values), errors="coerce")

    df = pd.DataFrame(
        {
            "time": pd.to_datetime(times, errors="coerce"),
            "temperature_c": _col("temperature_2m"),
            "humidity_pct": _col("relative_humidity_2m"),
            "precip_prob_pct": _col("precipitation_probability"),
            "precipitation_mm": _col("precipitation"),
            "weather_code": _col("weather_code"),
            "wind_speed_kmh": _col("wind_speed_10m"),
        }
    )
    df = df.dropna(subset=["time"]).sort_values("time").reset_index(drop=True)
    if df.empty:
        raise InvalidResponseError("Hourly forecast contains no valid timestamps.")
    return df


def _slice_next_24_hours(
    hourly_df: pd.DataFrame,
    observation_time: str,
    hours: int = HOURLY_WINDOW_HOURS,
) -> pd.DataFrame:
    """Return the rolling 24-hour slice starting at or near the current observation hour."""
    if hourly_df.empty:
        return hourly_df.copy()
    try:
        obs_ts = pd.Timestamp(observation_time).floor("h")
        window = hourly_df[hourly_df["time"] >= obs_ts].head(hours)
        if len(window) >= 6:
            return window.reset_index(drop=True)
    except (ValueError, TypeError):
        pass
    return hourly_df.head(hours).reset_index(drop=True)


def _build_daily_dataframe(daily_raw: dict[str, Any]) -> pd.DataFrame:
    """Parse Open-Meteo `daily` arrays into a typed 7-day DataFrame."""
    dates = daily_raw.get("time")
    if not isinstance(dates, list) or not dates:
        raise InvalidResponseError("Daily forecast payload contains no dates.")

    length = len(dates)

    def _num_col(key: str) -> pd.Series:
        values = daily_raw.get(key)
        if not isinstance(values, list) or len(values) != length:
            return pd.Series([np.nan] * length, dtype="float64")
        return pd.to_numeric(pd.Series(values), errors="coerce")

    def _str_col(key: str) -> list[str]:
        values = daily_raw.get(key)
        if not isinstance(values, list) or len(values) != length:
            return ["N/A"] * length
        return [format_iso_time(v) if isinstance(v, str) else "N/A" for v in values]

    codes = _num_col("weather_code")
    labels: list[str] = []
    icons: list[str] = []
    for raw_code in codes:
        cond = describe_weather_code(None if pd.isna(raw_code) else int(raw_code), is_day=True)
        labels.append(cond.label)
        icons.append(cond.icon)

    parsed_dates = pd.to_datetime(dates, errors="coerce")
    df = pd.DataFrame(
        {
            "date": parsed_dates,
            "day_label": parsed_dates.strftime("%a, %b %d"),
            "weather_code": codes,
            "condition": labels,
            "icon": icons,
            "temp_max_c": _num_col("temperature_2m_max"),
            "temp_min_c": _num_col("temperature_2m_min"),
            "sunrise": _str_col("sunrise"),
            "sunset": _str_col("sunset"),
            "precip_sum_mm": _num_col("precipitation_sum"),
            "precip_prob_max_pct": _num_col("precipitation_probability_max"),
            "wind_max_kmh": _num_col("wind_speed_10m_max"),
        }
    )
    df = df.dropna(subset=["date"]).reset_index(drop=True)
    if df.empty:
        raise InvalidResponseError("Daily forecast contains no valid dates.")
    return df


def _compute_24h_summary(hourly_24h_df: pd.DataFrame) -> ForecastSummary:
    """Compute descriptive summary metrics over the 24-hour hourly DataFrame."""
    temps = hourly_24h_df["temperature_c"].dropna().to_numpy(dtype=float)
    humidity = hourly_24h_df["humidity_pct"].dropna().to_numpy(dtype=float)
    precip = hourly_24h_df["precipitation_mm"].dropna().to_numpy(dtype=float)

    return ForecastSummary(
        min_temp_c=float(np.min(temps)) if temps.size > 0 else None,
        max_temp_c=float(np.max(temps)) if temps.size > 0 else None,
        avg_temp_c=float(np.mean(temps)) if temps.size > 0 else None,
        avg_humidity_pct=float(np.mean(humidity)) if humidity.size > 0 else None,
        total_precip_mm=float(np.sum(precip)) if precip.size > 0 else 0.0,
    )


def parse_weather_payload(
    raw_payload: dict[str, Any],
    location: LocationResult,
    fetched_at_iso: str | None = None,
) -> WeatherDashboardData:
    """Parse and validate a raw Open-Meteo response into structured dashboard data."""
    current_raw = raw_payload.get("current")
    hourly_raw = raw_payload.get("hourly")
    daily_raw = raw_payload.get("daily")
    if not all(isinstance(section, dict) for section in (current_raw, hourly_raw, daily_raw)):
        raise InvalidResponseError("Weather payload missing required 'current', 'hourly', or 'daily' dicts.")

    obs_time = str(current_raw.get("time") or "")
    weather_code = _safe_int(current_raw.get("weather_code"))
    is_day = bool(current_raw.get("is_day", 1))
    condition = describe_weather_code(weather_code, is_day=is_day)

    current = CurrentWeather(
        observation_time=obs_time,
        temperature_c=_safe_float(current_raw.get("temperature_2m")),
        apparent_temperature_c=_safe_float(current_raw.get("apparent_temperature")),
        humidity_pct=_safe_float(current_raw.get("relative_humidity_2m")),
        precipitation_mm=_safe_float(current_raw.get("precipitation")),
        wind_speed_kmh=_safe_float(current_raw.get("wind_speed_10m")),
        wind_direction_deg=_safe_float(current_raw.get("wind_direction_10m")),
        surface_pressure_hpa=_safe_float(current_raw.get("surface_pressure")),
        weather_code=weather_code,
        is_day=is_day,
        condition_label=condition.label,
        condition_icon=condition.icon,
    )

    hourly_full_df = _build_hourly_dataframe(hourly_raw)
    hourly_24h_df = _slice_next_24_hours(hourly_full_df, obs_time)
    daily_df = _build_daily_dataframe(daily_raw)
    summary_24h = _compute_24h_summary(hourly_24h_df)

    return WeatherDashboardData(
        location=location,
        current=current,
        hourly_24h_df=hourly_24h_df,
        hourly_full_df=hourly_full_df,
        daily_df=daily_df,
        summary_24h=summary_24h,
        timezone=str(raw_payload.get("timezone") or location.timezone or "UTC"),
        timezone_abbreviation=str(raw_payload.get("timezone_abbreviation") or ""),
        fetched_at_iso=fetched_at_iso or current_utc_iso(),
        source_name=DATA_SOURCE_NAME,
    )


def build_daily_display_dataframe(daily_df: pd.DataFrame, unit_system: UnitSystem) -> pd.DataFrame:
    """Create a formatted 7-day forecast DataFrame in the selected unit system."""
    df = daily_df.copy()
    if unit_system == "Fahrenheit":
        df["temp_max_display"] = df["temp_max_c"].apply(
            lambda v: round(celsius_to_fahrenheit(v), 1) if pd.notna(v) else np.nan
        )
        df["temp_min_display"] = df["temp_min_c"].apply(
            lambda v: round(celsius_to_fahrenheit(v), 1) if pd.notna(v) else np.nan
        )
        df["wind_max_display"] = df["wind_max_kmh"].apply(
            lambda v: round(kmh_to_mph(v), 1) if pd.notna(v) else np.nan
        )
    else:
        df["temp_max_display"] = df["temp_max_c"].round(1)
        df["temp_min_display"] = df["temp_min_c"].round(1)
        df["wind_max_display"] = df["wind_max_kmh"].round(1)
    return df


def build_hourly_display_dataframe(hourly_df: pd.DataFrame, unit_system: UnitSystem) -> pd.DataFrame:
    """Create a formatted hourly DataFrame with temperatures in the selected unit system."""
    df = hourly_df.copy()
    if unit_system == "Fahrenheit":
        df["temp_display"] = df["temperature_c"].apply(
            lambda v: round(celsius_to_fahrenheit(v), 1) if pd.notna(v) else np.nan
        )
        df["wind_display"] = df["wind_speed_kmh"].apply(
            lambda v: round(kmh_to_mph(v), 1) if pd.notna(v) else np.nan
        )
    else:
        df["temp_display"] = df["temperature_c"].round(1)
        df["wind_display"] = df["wind_speed_kmh"].round(1)
    return df


def export_forecast_to_csv(
    dashboard_data: WeatherDashboardData,
    unit_system: UnitSystem,
) -> str:
    """Serialize the 7-day daily forecast into a downloadable CSV string."""
    daily = build_daily_display_dataframe(dashboard_data.daily_df, unit_system)
    temp_unit = "F" if unit_system == "Fahrenheit" else "C"
    wind_unit = "mph" if unit_system == "Fahrenheit" else "km/h"

    export_df = pd.DataFrame(
        {
            "City": dashboard_data.location.display_name,
            "Date": daily["date"].dt.strftime("%Y-%m-%d"),
            "Day": daily["day_label"],
            "Condition": daily["condition"],
            f"Temp Max ({temp_unit})": daily["temp_max_display"],
            f"Temp Min ({temp_unit})": daily["temp_min_display"],
            "Sunrise": daily["sunrise"],
            "Sunset": daily["sunset"],
            "Precipitation Sum (mm)": daily["precip_sum_mm"].round(2),
            "Max Precip Probability (%)": daily["precip_prob_max_pct"].round(0),
            f"Max Wind ({wind_unit})": daily["wind_max_display"],
        }
    )
    return export_df.to_csv(index=False)
