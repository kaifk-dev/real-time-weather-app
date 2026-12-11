"""Unit tests for Open-Meteo Geocoding API client using mocked HTTP transport."""

import httpx
import pytest

from src.geocoding import search_cities
from src.utils import CityNotFoundError, GeocodingError, InvalidResponseError, RateLimitError


def test_search_cities_success(sample_geocoding_payload: dict) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert "Mumbai" in str(request.url)
        return httpx.Response(200, json=sample_geocoding_payload)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        results = search_cities("Mumbai", client=client)

    assert len(results) == 1
    assert results[0].name == "Mumbai"
    assert results[0].display_name == "Mumbai, Maharashtra, India"


def test_search_cities_empty_or_not_found() -> None:
    with pytest.raises(CityNotFoundError):
        search_cities("   ")

    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"generationtime_ms": 0.1})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(CityNotFoundError, match="No matching city"):
            search_cities("NonExistentCityXYZ", client=client)


def test_search_cities_rate_limit_and_errors() -> None:
    def rate_limit(_: httpx.Request) -> httpx.Response:
        return httpx.Response(429)

    with httpx.Client(transport=httpx.MockTransport(rate_limit)) as client:
        with pytest.raises(RateLimitError):
            search_cities("Mumbai", client=client)

    def server_err(_: httpx.Request) -> httpx.Response:
        return httpx.Response(503)

    with httpx.Client(transport=httpx.MockTransport(server_err)) as client:
        with pytest.raises(GeocodingError, match="HTTP 503"):
            search_cities("Mumbai", client=client)

    def timeout(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timeout", request=request)

    with httpx.Client(transport=httpx.MockTransport(timeout)) as client:
        with pytest.raises(GeocodingError, match="timed out"):
            search_cities("Mumbai", client=client)

    def bad_json(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"{invalid")

    with httpx.Client(transport=httpx.MockTransport(bad_json)) as client:
        with pytest.raises(InvalidResponseError):
            search_cities("Mumbai", client=client)
