"""
Pure geo-math helpers — no external API calls, no FastAPI imports.
Kept separate from maps_service.py so distance/containment logic is
independently testable.
"""

import math


def haversine_distance_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two lat/lng points, in meters."""
    earth_radius_m = 6_371_000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    return 2 * earth_radius_m * math.asin(math.sqrt(a))


def point_in_bounding_box(lat: float, lng: float, viewport: dict) -> bool:
    """
    viewport: {"ne_lat": ..., "ne_lng": ..., "sw_lat": ..., "sw_lng": ...}
    Note: doesn't handle boxes that cross the antimeridian (lng ±180) —
    not a practical concern for single-city places like malls or stadiums.
    """
    return (
        viewport["sw_lat"] <= lat <= viewport["ne_lat"]
        and viewport["sw_lng"] <= lng <= viewport["ne_lng"]
    )
