"""
Application configuration.

Loads settings from environment variables (and a local .env file, if present).
Never hardcode secrets here — use .env for local dev and real environment
variables in production / CI.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized app configuration."""

    google_maps_api_key: str = ""
    app_name: str = "Geo + Prompt Agent API"
    app_version: str = "1.0.0"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
