"""Unit tests for Open-Meteo Weather Forecast API client using mocked HTTP transport."""

import httpx
import pytest

from src.utils import InvalidResponseError, RateLimitError, WeatherAPIError
from src.weather_api import fetch_weather_forecast


def test_fetch_weather_forecast_success(sample_weather_payload: dict) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert "forecast" in str(request.url)
        return httpx.Response(200, json=sample_weather_payload)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        payload = fetch_weather_forecast(19.07, 72.88, client=client)

    assert "current" in payload
    assert "hourly" in payload
    assert "daily" in payload


def test_fetch_weather_forecast_error_handling() -> None:
    def rate_limit(_: httpx.Request) -> httpx.Response:
        return httpx.Response(429)

    with httpx.Client(transport=httpx.MockTransport(rate_limit)) as client:
        with pytest.raises(RateLimitError):
            fetch_weather_forecast(19.07, 72.88, client=client)

    def api_error_flag(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"error": True, "reason": "Invalid coordinate"})

    with httpx.Client(transport=httpx.MockTransport(api_error_flag)) as client:
        with pytest.raises(WeatherAPIError, match="Invalid coordinate"):
            fetch_weather_forecast(999.0, 999.0, client=client)

    def missing_sections(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"current": {}})

    with httpx.Client(transport=httpx.MockTransport(missing_sections)) as client:
        with pytest.raises(InvalidResponseError, match="missing required sections"):
            fetch_weather_forecast(19.07, 72.88, client=client)

    def timeout(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("timeout", request=request)

    with httpx.Client(transport=httpx.MockTransport(timeout)) as client:
        with pytest.raises(WeatherAPIError, match="timed out"):
            fetch_weather_forecast(19.07, 72.88, client=client)
