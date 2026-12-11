# Real-Time Weather Analytics Dashboard

A modular, portfolio-ready real-time weather analytics web application built with **Python 3.12**, **Streamlit**, **Plotly**, **Pandas**, **NumPy**, and **HTTPX**, powered by the free **Open-Meteo Weather & Geocoding APIs** (no API key required).

> **Note:** This repository is a rebuilt portfolio version of an earlier weather application, redesigned with strict API validation, unit-tested data processing, interactive Plotly visualizations, and automated CI checks.

---

## Features

- **Worldwide City Search (Default: Mumbai):** Resolves global city names via the Open-Meteo Geocoding API with disambiguation when multiple cities share a name.
- **Real-Time Conditions Banner & Metrics:** Displays live temperature, apparent ("feels like") temperature, relative humidity, wind speed and 16-point compass direction, precipitation, surface pressure, sunrise/sunset times, observation time, and UTC fetch timestamp.
- **24-Hour Interactive Trends:**
  - Rolling 24-hour temperature line & area chart starting from the current observation hour
  - Dual-axis 24-hour relative humidity, precipitation probability, and rainfall chart
- **7-Day Weather Forecast:** Visual daily forecast cards with WMO weather icons, condition descriptions, high/low temperatures, precipitation totals/probabilities, and sunrise/sunset times, paired with an interactive 7-day temperature range chart.
- **Instant Unit Switching:** Toggle between **Celsius (`°C`, `km/h`)** and **Fahrenheit (`°F`, `mph`)** with zero additional API calls.
- **City Location Map & CSV Export:** Displays the resolved city coordinates on an interactive map and provides one-click CSV export of the 7-day forecast.
- **Caching, Auto-Refresh & Error Handling:** Uses `st.cache_data` (10-minute TTL), a manual **Refresh Now** control, optional 5-minute auto-refresh, request timeouts, and graceful handling of invalid cities, HTTP rate limits (`429`), network timeouts, and missing fields.

---

## Technology Stack

- **Language:** Python 3.12
- **Frontend:** Streamlit (`st.cache_data`, `st.fragment`, `st.map`, `AppTest`)
- **APIs:** Open-Meteo Geocoding API & Open-Meteo Weather Forecast API (free, no API key required)
- **HTTP Client:** HTTPX
- **Data Processing:** Pandas & NumPy
- **Visualizations:** Plotly
- **Testing & CI:** Pytest & GitHub Actions

---

## Architecture

```mermaid
flowchart LR
    U[User / Browser] --> UI[Streamlit Dashboard<br/>app.py]
    UI --> GEO[Geocoding Client<br/>src/geocoding.py]
    UI --> API[Forecast Client<br/>src/weather_api.py]
    GEO -->|GET /v1/search| OM_GEO[(Open-Meteo Geocoding API)]
    API -->|GET /v1/forecast| OM_WX[(Open-Meteo Forecast API)]
    API --> PROC[Data Processing & CSV Export<br/>src/data_processing.py]
    PROC --> VIZ[Plotly Charts & Map Builder<br/>src/visualizations.py]
    VIZ --> UI
```

---

## Installation

### Prerequisites

- **Python 3.12**

### Setup

1. **Clone the repository and enter the folder:**

   ```bash
   git clone https://github.com/kaifk-dev/real-time-weather-app.git
   cd real-time-weather-app
   ```

2. **Create and activate a virtual environment:**

   - **Windows (PowerShell):**
     ```powershell
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```
   - **macOS / Linux:**
     ```bash
     python3.12 -m venv .venv
     source .venv/bin/activate
     ```

3. **Install dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

---

## Usage

### Run the Streamlit Dashboard

```bash
streamlit run app.py
```

Open the local URL shown in your terminal (typically `http://localhost:8501`). By default, the app loads live weather data for **Mumbai, Maharashtra, India**. Use the sidebar to search any city, switch between **Celsius** and **Fahrenheit**, refresh cached data, or enable 5-minute auto-refresh.

### Run the Automated Test Suite

```bash
pytest -v
```

---

## API Source Attribution

Weather forecasts and city geocoding are provided by **[Open-Meteo](https://open-meteo.com/)**:

- **Geocoding API:** `https://geocoding-api.open-meteo.com/v1/search`
- **Weather Forecast API:** `https://api.open-meteo.com/v1/forecast`

Both endpoints are free for non-commercial use and require no API key.

---

## Project Structure

```text
real-time-weather-app/
├── .github/
│   └── workflows/
│       └── ci.yml                 # GitHub Actions pytest workflow on Python 3.12
├── screenshots/
│   └── .gitkeep                   # Directory reserved for dashboard screenshots
├── src/
│   ├── __init__.py
│   ├── config.py                  # API endpoints, timeouts, cache TTL, WMO mappings
│   ├── data_processing.py         # Payload parsing, 24h/7d DataFrames, CSV export
│   ├── geocoding.py               # Open-Meteo city search client
│   ├── utils.py                   # Exceptions, logging, unit & compass conversions
│   ├── visualizations.py          # Plotly figures & map DataFrame helpers
│   └── weather_api.py             # Open-Meteo forecast client & schema validation
├── tests/
│   ├── conftest.py                # Mocked Open-Meteo API fixtures
│   ├── test_app.py                # Streamlit AppTest UI smoke tests
│   ├── test_data_processing.py    # Parsing, missing-field, conversion, CSV tests
│   ├── test_geocoding.py          # Mocked geocoding & error-handling tests
│   ├── test_utils.py              # Conversion, compass, formatting, WMO tests
│   ├── test_visualizations.py     # Plotly trace & map DataFrame tests
│   └── test_weather_api.py        # Mocked forecast API & error-handling tests
├── .gitignore
├── README.md
├── app.py                         # Streamlit dashboard entrypoint
└── requirements.txt
```

---

## Test Results

Executed `pytest -v` in the Python 3.12.10 virtual environment using mocked Open-Meteo HTTP responses (`httpx.MockTransport` and `unittest.mock.patch`) and Streamlit `AppTest`:

- **15 passed** (0 failed, 0 skipped) across `tests/test_app.py`, `tests/test_data_processing.py`, `tests/test_geocoding.py`, `tests/test_utils.py`, `tests/test_visualizations.py`, and `tests/test_weather_api.py`.

---

## Screenshots

The `screenshots/` directory is included for portfolio visual captures. Live browser screenshots were not captured automatically during build verification because headless Chrome remote debugging (`DevToolsActivePort`) was not active in the environment. You can add screenshots locally after running `streamlit run app.py`.

---

## Known Limitations

- **Upstream Rate Limits & Availability:** Relies on public Open-Meteo API availability; high request volume from a shared IP can trigger HTTP `429` responses (handled gracefully with user-facing retry guidance).
- **No Persistent Database:** Forecast history and user preferences (selected city, unit toggle) exist only for the active Streamlit session.
- **English Geocoding Labels:** City search requests `language=en` from Open-Meteo Geocoding.

---

## Future Improvements

- Multi-city side-by-side comparison view and saved favorite locations in browser local storage.
- Air Quality Index (AQI) and UV index panels using the Open-Meteo Air Quality API.
- Historical weather comparison overlay (e.g., past 7 days vs. next 7 days).
