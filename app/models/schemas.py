"""
Pydantic schemas shared across routers.

Keeping these separate from route logic makes the API self-documenting:
FastAPI uses these models to generate the OpenAPI schema shown at /docs.
"""

from typing import List, Optional
from pydantic import BaseModel, Field


# ---------- Geo ----------

class GeoLookupRequest(BaseModel):
    address: str = Field(
        ...,
        min_length=3,
        description="A human-readable address or place name, e.g. 'San Salvador, El Salvador'.",
        examples=["San Salvador, El Salvador"],
    )


class GeoLookupResponse(BaseModel):
    address: str
    formatted_address: str
    latitude: float
    longitude: float
    altitude_meters: Optional[float] = Field(
        None, description="Elevation in meters. Null if the Elevation API call failed."
    )


# ---------- Prompt ----------

class PromptAnalyzeRequest(BaseModel):
    text: str = Field(..., min_length=1, description="The prompt or text to analyze.")


class PromptAnalyzeResponse(BaseModel):
    word_count: int
    char_count: int
    sentence_count: int
    avg_word_length: float
    complexity_score: float = Field(
        ..., description="0-10 heuristic score based on sentence length and vocabulary variety."
    )
    flags: List[str] = Field(
        default_factory=list,
        description="Quality warnings, e.g. 'too_short', 'no_punctuation'.",
    )


# ---------- Combined ----------

class GeoEnrichRequest(BaseModel):
    text: str = Field(..., min_length=1, description="The prompt or text to analyze.")
    address: Optional[str] = Field(
        None, description="Optional address to geolocate alongside the prompt analysis."
    )


class GeoEnrichResponse(BaseModel):
    prompt_analysis: PromptAnalyzeResponse
    geo_data: Optional[GeoLookupResponse] = None
    geo_error: Optional[str] = Field(
        None, description="Populated instead of geo_data if the Maps API call failed."
    )
    summary: str
