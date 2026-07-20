"""
Wrapper around the Google Maps Geocoding and Elevation APIs.

Both are the same REST APIs you already used from AppScript — here they're
called with plain HTTP requests instead.
"""

import requests
from app.config import settings

GEOCODE_URL = "https://maps.googleapis.com/maps/api/geocode/json"
ELEVATION_URL = "https://maps.googleapis.com/maps/api/elevation/json"
PLACES_FIND_URL = "https://maps.googleapis.com/maps/api/place/findplacefromtext/json"


class MapsServiceError(Exception):
    """Raised when a Google Maps API call fails or returns no results."""


def geocode_address(address: str) -> dict:
    """Turn a human-readable address into lat/lng + formatted address."""
    if not settings.google_maps_api_key:
        raise MapsServiceError("GOOGLE_MAPS_API_KEY is not configured on the server.")

    params = {"address": address, "key": settings.google_maps_api_key}
    response = requests.get(GEOCODE_URL, params=params, timeout=10)
    response.raise_for_status()
    data = response.json()

    if data.get("status") != "OK" or not data.get("results"):
        raise MapsServiceError(
            f"Geocoding failed for '{address}': {data.get('status', 'UNKNOWN_ERROR')}"
        )

    result = data["results"][0]
    location = result["geometry"]["location"]
    return {
        "formatted_address": result.get("formatted_address", address),
        "latitude": location["lat"],
        "longitude": location["lng"],
    }


def get_elevation(latitude: float, longitude: float) -> float:
    """Return elevation in meters for a given lat/lng."""
    if not settings.google_maps_api_key:
        raise MapsServiceError("GOOGLE_MAPS_API_KEY is not configured on the server.")

    params = {
        "locations": f"{latitude},{longitude}",
        "key": settings.google_maps_api_key,
    }
    response = requests.get(ELEVATION_URL, params=params, timeout=10)
    response.raise_for_status()
    data = response.json()

    if data.get("status") != "OK" or not data.get("results"):
        raise MapsServiceError(
            f"Elevation lookup failed: {data.get('status', 'UNKNOWN_ERROR')}"
        )

    return data["results"][0]["elevation"]


def lookup_address(address: str) -> dict:
    """Full lookup: geocode, then fetch elevation for the resolved coordinates."""
    geo = geocode_address(address)
    altitude = None
    try:
        altitude = get_elevation(geo["latitude"], geo["longitude"])
    except MapsServiceError:
        # Elevation failing shouldn't sink the whole lookup — coordinates are
        # still useful on their own. This mirrors the "graceful degradation"
        # rule defined in the agent skill.
        altitude = None

    return {
        "address": address,
        "formatted_address": geo["formatted_address"],
        "latitude": geo["latitude"],
        "longitude": geo["longitude"],
        "altitude_meters": altitude,
    }


def find_place(query: str) -> dict:
    """
    Resolve a place name or address to its center point and (when available)
    bounding box, using the Places API "Find Place From Text" endpoint.
    Better suited than plain geocoding for named venues like malls or
    stadiums, since it can match on business name, not just address.
    """
    if not settings.google_maps_api_key:
        raise MapsServiceError("GOOGLE_MAPS_API_KEY is not configured on the server.")

    params = {
        "input": query,
        "inputtype": "textquery",
        "fields": "name,formatted_address,geometry",
        "key": settings.google_maps_api_key,
    }
    response = requests.get(PLACES_FIND_URL, params=params, timeout=10)
    response.raise_for_status()
    data = response.json()

    if data.get("status") != "OK" or not data.get("candidates"):
        raise MapsServiceError(
            f"Place lookup failed for '{query}': {data.get('status', 'UNKNOWN_ERROR')}"
        )

    candidate = data["candidates"][0]
    geometry = candidate.get("geometry", {})
    location = geometry.get("location", {})
    viewport_raw = geometry.get("viewport")

    viewport = None
    if viewport_raw:
        viewport = {
            "ne_lat": viewport_raw["northeast"]["lat"],
            "ne_lng": viewport_raw["northeast"]["lng"],
            "sw_lat": viewport_raw["southwest"]["lat"],
            "sw_lng": viewport_raw["southwest"]["lng"],
        }

    return {
        "name": candidate.get("name", query),
        "formatted_address": candidate.get("formatted_address", query),
        "latitude": location.get("lat"),
        "longitude": location.get("lng"),
        "viewport": viewport,
    }
