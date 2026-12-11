"""Open-Meteo Geocoding API client for resolving city names to coordinates."""

from __future__ import annotations

from dataclasses import dataclass

import httpx

from src.config import GEOCODING_API_URL, REQUEST_TIMEOUT_SECONDS
from src.utils import (
    CityNotFoundError,
    GeocodingError,
    InvalidResponseError,
    RateLimitError,
    get_logger,
)

logger = get_logger("geocoding")


@dataclass(frozen=True)
class LocationResult:
    """Resolved geographic location returned by the Open-Meteo Geocoding API."""

    name: str
    latitude: float
    longitude: float
    country: str = ""
    country_code: str = ""
    admin1: str = ""
    timezone: str = "auto"
    population: int | None = None
    elevation: float | None = None

    @property
    def display_name(self) -> str:
        """Build a concise human-readable location label."""
        parts = [self.name]
        if self.admin1 and self.admin1.lower() != self.name.lower():
            parts.append(self.admin1)
        if self.country:
            parts.append(self.country)
        return ", ".join(parts)


def search_cities(
    query: str,
    count: int = 5,
    client: httpx.Client | None = None,
    timeout: float = REQUEST_TIMEOUT_SECONDS,
) -> list[LocationResult]:
    """Search worldwide cities via the Open-Meteo Geocoding API."""
    cleaned = query.strip() if isinstance(query, str) else ""
    if not cleaned:
        raise CityNotFoundError("Please enter a city name to search.")

    params = {
        "name": cleaned,
        "count": max(1, min(count, 20)),
        "language": "en",
        "format": "json",
    }

    try:
        if client is not None:
            response = client.get(GEOCODING_API_URL, params=params, timeout=timeout)
        else:
            with httpx.Client(timeout=timeout) as http_client:
                response = http_client.get(GEOCODING_API_URL, params=params)
    except httpx.TimeoutException as exc:
        logger.warning("Geocoding request timed out for query '%s'.", cleaned)
        raise GeocodingError("Location lookup timed out. Please try again.") from exc
    except httpx.HTTPError as exc:
        logger.warning("Geocoding transport error: %s", exc.__class__.__name__)
        raise GeocodingError("Unable to reach the geocoding service. Check your connection.") from exc

    if response.status_code == 429:
        logger.warning("Geocoding API rate limit encountered.")
        raise RateLimitError("Geocoding service rate limit reached. Please wait a moment and retry.")
    if response.status_code >= 400:
        logger.warning("Geocoding API returned HTTP %d.", response.status_code)
        raise GeocodingError(f"Geocoding service returned HTTP {response.status_code}.")

    try:
        payload = response.json()
    except ValueError as exc:
        raise InvalidResponseError("Geocoding service returned invalid JSON.") from exc

    raw_results = payload.get("results")
    if not raw_results:
        raise CityNotFoundError(f"No matching city found for '{cleaned}'.")

    locations: list[LocationResult] = []
    for item in raw_results:
        try:
            locations.append(
                LocationResult(
                    name=str(item["name"]),
                    latitude=float(item["latitude"]),
                    longitude=float(item["longitude"]),
                    country=str(item.get("country") or ""),
                    country_code=str(item.get("country_code") or ""),
                    admin1=str(item.get("admin1") or ""),
                    timezone=str(item.get("timezone") or "auto"),
                    population=int(item["population"]) if item.get("population") is not None else None,
                    elevation=float(item["elevation"]) if item.get("elevation") is not None else None,
                )
            )
        except (KeyError, TypeError, ValueError) as exc:
            logger.warning("Skipping malformed geocoding record: %s", exc)
            continue

    if not locations:
        raise InvalidResponseError("Geocoding service returned no valid location entries.")

    return locations
