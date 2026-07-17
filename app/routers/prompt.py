from fastapi import APIRouter

from app.models.schemas import (
    PromptAnalyzeRequest,
    PromptAnalyzeResponse,
    GeoEnrichRequest,
    GeoEnrichResponse,
    GeoLookupResponse,
)
from app.services.prompt_service import analyze_prompt
from app.services.maps_service import lookup_address, MapsServiceError

router = APIRouter(prefix="/prompt", tags=["Prompt"])


@router.post(
    "/analyze",
    response_model=PromptAnalyzeResponse,
    summary="Analyze a text prompt",
    description=(
        "Computes word/char/sentence counts, a 0-10 complexity heuristic, and "
        "quality flags (e.g. too_short, no_punctuation, repetitive)."
    ),
)
def prompt_analyze(payload: PromptAnalyzeRequest) -> PromptAnalyzeResponse:
    return PromptAnalyzeResponse(**analyze_prompt(payload.text))


@router.post(
    "/geo-enrich",
    response_model=GeoEnrichResponse,
    summary="Analyze a prompt and optionally attach geo context",
    description=(
        "Runs prompt analysis and, if an address is provided, resolves it to "
        "coordinates + altitude in the same call. This is the endpoint the "
        "agent skill instructs the agent to prefer over calling /prompt/analyze "
        "and /geo/lookup separately, so both pieces of data stay atomic."
    ),
)
def prompt_geo_enrich(payload: GeoEnrichRequest) -> GeoEnrichResponse:
    analysis = analyze_prompt(payload.text)

    geo_data = None
    geo_error = None
    if payload.address:
        try:
            geo_data = lookup_address(payload.address)
        except MapsServiceError as exc:
            # Graceful degradation: don't fail the whole request just because
            # the geo lookup failed. Return what we have plus a clear error.
            geo_error = str(exc)

    summary_parts = [
        f"Prompt has {analysis['word_count']} words "
        f"(complexity {analysis['complexity_score']}/10)."
    ]
    if geo_data:
        alt = geo_data["altitude_meters"]
        alt_text = f"{alt:.1f} m" if alt is not None else "unknown"
        summary_parts.append(
            f"Location '{geo_data['formatted_address']}' at "
            f"({geo_data['latitude']:.4f}, {geo_data['longitude']:.4f}), altitude {alt_text}."
        )
    elif geo_error:
        summary_parts.append(f"Geo lookup unavailable: {geo_error}")

    return GeoEnrichResponse(
        prompt_analysis=PromptAnalyzeResponse(**analysis),
        geo_data=GeoLookupResponse(**geo_data) if geo_data else None,
        geo_error=geo_error,
        summary=" ".join(summary_parts),
    )
