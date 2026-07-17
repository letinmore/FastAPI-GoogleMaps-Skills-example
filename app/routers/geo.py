from fastapi import APIRouter, HTTPException

from app.models.schemas import GeoLookupRequest, GeoLookupResponse
from app.services.maps_service import lookup_address, MapsServiceError

router = APIRouter(prefix="/geo", tags=["Geo"])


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
