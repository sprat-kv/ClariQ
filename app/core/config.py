"""
FastAPI application configuration.
"""

from pydantic import Field
from pydantic_settings import BaseSettings
from typing import List


class FastAPISettings(BaseSettings):
    """FastAPI application settings."""
    
    title: str = Field("G-SIA API", env="FASTAPI_TITLE")
    description: str = Field("GovAI Secure Intelligence Assistant API", env="FASTAPI_DESCRIPTION")
    version: str = Field("0.1.0", env="FASTAPI_VERSION")
    debug: bool = Field(False, env="FASTAPI_DEBUG")
    
    # CORS settings
    cors_origins: List[str] = Field(["*"], env="CORS_ORIGINS")
    cors_allow_credentials: bool = Field(True, env="CORS_ALLOW_CREDENTIALS")
    cors_allow_methods: List[str] = Field(["*"], env="CORS_ALLOW_METHODS")
    cors_allow_headers: List[str] = Field(["*"], env="CORS_ALLOW_HEADERS")
    
    # Rate limiting
    rate_limit_requests: int = Field(100, env="RATE_LIMIT_REQUESTS")
    rate_limit_window: int = Field(60, env="RATE_LIMIT_WINDOW")  # seconds
    
    # JWT settings
    jwt_secret_key: str = Field(..., env="FASTAPI_JWT_SECRET_KEY")
    jwt_algorithm: str = Field("HS256", env="FASTAPI_JWT_ALGORITHM")
    jwt_access_token_expire_minutes: int = Field(30, env="FASTAPI_JWT_ACCESS_TOKEN_EXPIRE_MINUTES")
    
    # Security
    enable_auth: bool = Field(True, env="FASTAPI_ENABLE_AUTH")
    
    model_config = {"env_prefix": "FASTAPI_", "extra": "ignore"}


class Settings(BaseSettings):
    """Main application settings."""
    
    fastapi: FastAPISettings = Field(default_factory=FastAPISettings)
    
    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "case_sensitive": False, "extra": "ignore"}


def get_fastapi_settings() -> FastAPISettings:
    """Get FastAPI settings."""
    try:
        # Try to load from .env file first
        import os
        from pathlib import Path
        
        # Get the project root directory (where .env file is located)
        project_root = Path(__file__).parent.parent.parent
        env_file = project_root / ".env"
        
        if env_file.exists():
            # Load environment variables from .env file
            from dotenv import load_dotenv
            load_dotenv(env_file)
        
        return Settings().fastapi
    except Exception as e:
        # For testing purposes, return default settings
        print(f"Warning: Failed to load settings from environment: {e}")
        return FastAPISettings(
            title="G-SIA API",
            description="GovAI Secure Intelligence Assistant API",
            version="0.1.0",
            debug=True,
            cors_origins=["*"],
            cors_allow_credentials=True,
            cors_allow_methods=["*"],
            cors_allow_headers=["*"],
            rate_limit_requests=100,
            rate_limit_window=60,
            jwt_secret_key="test-secret-key-for-development-only",
            jwt_algorithm="HS256",
            jwt_access_token_expire_minutes=30,
            enable_auth=False  # Default to disabled for testing
        )
