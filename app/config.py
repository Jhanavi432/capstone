"""ClaimFlow AI Configuration - Gemini Edition"""

import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from .env"""

    # Gemini API (switched from Claude)
    google_api_key: str = os.getenv("GOOGLE_API_KEY", "")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

    # Legacy Claude support (for backwards compatibility)
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    claude_model: str = os.getenv("CLAUDE_MODEL", "claude-sonnet-5")

    # Database
    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql://claimflow:claimflow@localhost:5432/claimflow"
    )

    # API Server
    api_host: str = os.getenv("API_HOST", "0.0.0.0")
    api_port: int = int(os.getenv("API_PORT", "8000"))

    # Dashboard
    api_base_url: str = os.getenv("API_BASE_URL", "http://localhost:8000")

    # Debug
    debug: bool = os.getenv("DEBUG", "false").lower() == "true"

    # Mock mode (for testing without API key)
    mock_mode: bool = os.getenv("MOCK_MODE", "false").lower() == "true"

    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"


# Global settings instance
settings = Settings()
