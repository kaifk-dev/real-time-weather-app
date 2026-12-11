"""Interactive Plotly charts and map DataFrame builders."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from src.data_processing import (
    build_daily_display_dataframe,
    build_hourly_display_dataframe,
)
from src.geocoding import LocationResult
from src.utils import UnitSystem, temperature_unit_symbol


def create_24h_temperature_chart(
    hourly_24h_df: pd.DataFrame,
    unit_system: UnitSystem,
) -> go.Figure:
    """Build an interactive 24-hour temperature line and area Plotly chart."""
    display_df = build_hourly_display_dataframe(hourly_24h_df, unit_system)
    unit = temperature_unit_symbol(unit_system)

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=display_df["time"],
            y=display_df["temp_display"],
            mode="lines+markers",
            name=f"Temperature ({unit})",
            line={"color": "#2563EB", "width": 3},
            marker={"size": 6, "color": "#1D4ED8"},
            fill="tozeroy",
            fillcolor="rgba(37, 99, 235, 0.12)",
            hovertemplate=f"%{{x|%a %H:%M}}<br>Temp: %{{y:.1f}} {unit}<extra></extra>",
        )
    )

    fig.update_layout(
        title="24-Hour Temperature Trend",
        xaxis_title="Local Time",
        yaxis_title=f"Temperature ({unit})",
        hovermode="x unified",
        margin={"l": 16, "r": 16, "t": 44, "b": 16},
        height=340,
        template="plotly_white",
    )
    return fig


def create_humidity_precip_chart(hourly_24h_df: pd.DataFrame) -> go.Figure:
    """Build a dual-axis 24-hour humidity and precipitation chart."""
    fig = make_subplots(specs=[[{"secondary_y": True}]])

    fig.add_trace(
        go.Bar(
            x=hourly_24h_df["time"],
            y=hourly_24h_df["precip_prob_pct"],
            name="Precip Probability (%)",
            marker_color="rgba(14, 165, 233, 0.45)",
            hovertemplate="%{x|%a %H:%M}<br>Precip Prob: %{y:.0f}%<extra></extra>",
        ),
        secondary_y=False,
    )

    fig.add_trace(
        go.Scatter(
            x=hourly_24h_df["time"],
            y=hourly_24h_df["humidity_pct"],
            name="Relative Humidity (%)",
            mode="lines+markers",
            line={"color": "#10B981", "width": 2.5},
            marker={"size": 5},
            hovertemplate="%{x|%a %H:%M}<br>Humidity: %{y:.0f}%<extra></extra>",
        ),
        secondary_y=True,
    )

    fig.add_trace(
        go.Scatter(
            x=hourly_24h_df["time"],
            y=hourly_24h_df["precipitation_mm"],
            name="Precipitation (mm)",
            mode="lines",
            line={"color": "#0284C7", "width": 2, "dash": "dot"},
            hovertemplate="%{x|%a %H:%M}<br>Precip: %{y:.2f} mm<extra></extra>",
        ),
        secondary_y=False,
    )

    fig.update_layout(
        title="24-Hour Humidity & Precipitation",
        xaxis_title="Local Time",
        hovermode="x unified",
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "x": 0},
        margin={"l": 16, "r": 16, "t": 60, "b": 16},
        height=340,
        template="plotly_white",
    )
    fig.update_yaxes(title_text="Precip Prob (%) / Rain (mm)", range=[0, 105], secondary_y=False)
    fig.update_yaxes(title_text="Humidity (%)", range=[0, 105], secondary_y=True)
    return fig


def create_daily_range_chart(
    daily_df: pd.DataFrame,
    unit_system: UnitSystem,
) -> go.Figure:
    """Build a 7-day high/low temperature comparison Plotly chart."""
    display_df = build_daily_display_dataframe(daily_df, unit_system)
    unit = temperature_unit_symbol(unit_system)

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=display_df["day_label"],
            y=display_df["temp_max_display"],
            mode="lines+markers",
            name=f"High ({unit})",
            line={"color": "#EF4444", "width": 3},
            marker={"size": 7},
            hovertemplate=f"%{{x}}<br>High: %{{y:.1f}} {unit}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=display_df["day_label"],
            y=display_df["temp_min_display"],
            mode="lines+markers",
            name=f"Low ({unit})",
            line={"color": "#3B82F6", "width": 3},
            marker={"size": 7},
            fill="tonexty",
            fillcolor="rgba(59, 130, 246, 0.10)",
            hovertemplate=f"%{{x}}<br>Low: %{{y:.1f}} {unit}<extra></extra>",
        )
    )

    fig.update_layout(
        title="7-Day Temperature Range",
        xaxis_title="Day",
        yaxis_title=f"Temperature ({unit})",
        hovermode="x unified",
        margin={"l": 16, "r": 16, "t": 44, "b": 16},
        height=320,
        template="plotly_white",
    )
    return fig


def build_location_map_df(location: LocationResult) -> pd.DataFrame:
    """Create a minimal DataFrame compatible with `st.map`."""
    return pd.DataFrame(
        [
            {
                "lat": float(location.latitude),
                "lon": float(location.longitude),
                "city": location.display_name,
            }
        ]
    )
