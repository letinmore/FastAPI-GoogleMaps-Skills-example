from fastapi import APIRouter, HTTPException

from app.models.schemas import (
    GeoLookupRequest,
    GeoLookupResponse,
    PlaceContainsRequest,
    PlaceContainsResponse,
)
from app.services.maps_service import lookup_address, find_place, MapsServiceError
from app.services.geo_math import haversine_distance_meters, point_in_bounding_box

router = APIRouter(prefix="/geo", tags=["Geo"])

# Used only when the place has no viewport from the Places API AND the
# caller didn't supply a radius_meters override.
DEFAULT_FALLBACK_RADIUS_METERS = 150


@router.post(
    "/lookup",
    response_model=GeoLookupResponse,
    summary="Resolve an address to coordinates and altitude",
    description=(
        "Geocodes a human-readable address using the Google Maps Geocoding API, "
        "then fetches its elevation via the Elevation API. If elevation lookup "
        "fails, altitude_meters will be null rather than failing the request."
    ),
)
def geo_lookup(payload: GeoLookupRequest) -> GeoLookupResponse:
    try:
        result = lookup_address(payload.address)
    except MapsServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return GeoLookupResponse(**result)


@router.post(
    "/contains",
    response_model=PlaceContainsResponse,
    summary="Check whether a point is inside a named place",
    description=(
        "Resolves 'place' (a name or address, e.g. a mall or stadium) via the "
        "Places API, then checks whether 'point' (e.g. a person's or vehicle's "
        "GPS location) falls inside it. By default this uses the place's actual "
        "bounding box for a shape-aware check. If 'radius_meters' is supplied, "
        "that overrides the default and instead checks straight-line distance "
        "from the place's center point — useful when you want a looser or "
        "stricter tolerance than the place's real footprint."
    ),
)
def geo_contains(payload: PlaceContainsRequest) -> PlaceContainsResponse:
    try:
        place = find_place(payload.place)
    except MapsServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    distance = haversine_distance_meters(
        payload.point.latitude,
        payload.point.longitude,
        place["latitude"],
        place["longitude"],
    )

    radius_used = None
    if payload.radius_meters is not None:
        method = "radius"
        radius_used = payload.radius_meters
        is_inside = distance <= payload.radius_meters
    elif place["viewport"] is not None:
        method = "bounding_box"
        is_inside = point_in_bounding_box(
            payload.point.latitude, payload.point.longitude, place["viewport"]
        )
    else:
        # No bounding box available for this place (rare) and caller didn't
        # give a radius — fall back to a conservative default rather than
        # failing the request. Mirrors the skill's graceful-degradation rule.
        method = "radius"
        radius_used = DEFAULT_FALLBACK_RADIUS_METERS
        is_inside = distance <= DEFAULT_FALLBACK_RADIUS_METERS

    return PlaceContainsResponse(
        place_name=place["name"],
        place_formatted_address=place["formatted_address"],
        place_latitude=place["latitude"],
        place_longitude=place["longitude"],
        point_latitude=payload.point.latitude,
        point_longitude=payload.point.longitude,
        distance_meters=round(distance, 2),
        method=method,
        radius_meters=radius_used,
        is_inside=is_inside,
    )
