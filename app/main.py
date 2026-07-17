"""
Application entrypoint.

Run locally with:
    uvicorn app.main:app --reload

Docs will be available at http://127.0.0.1:8000/docs
"""

from fastapi import FastAPI

from app.config import settings
from app.routers import geo, prompt

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "A small API combining prompt/text analysis with geolocation "
        "(coordinates + altitude via Google Maps). Built as a base for an "
        "AI agent extended with a custom Agent Skill in "
        "`.github/skills/api-workflow-guard/SKILL.md`."
    ),
)

app.include_router(geo.router)
app.include_router(prompt.router)


@app.get("/", tags=["Health"], summary="Health check / API info")
def root():
    return {
        "status": "ok",
        "name": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
    }
