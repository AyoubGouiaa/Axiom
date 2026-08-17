from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/ — resolves to this repo's backend root regardless of CWD.
PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Application ---
    app_name: str = "AXIOM Backend"
    app_version: str = "0.1.0"
    environment: Literal["development", "test", "production"] = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    # --- Security ---
    # Required. Generate with: python -c "import secrets; print(secrets.token_urlsafe(64))"
    secret_key: str = Field(..., min_length=32)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # --- Supabase Auth ---
    # Base URL of the Supabase Auth (GoTrue) service, e.g.
    #   https://<project-ref>.supabase.co/auth/v1
    # Used as the JWT issuer and the source of the public JWKS signing keys.
    supabase_auth_url: str = Field(..., min_length=1)

    # `aud` claim expected on user access tokens ("authenticated").
    supabase_jwt_audience: str = "authenticated"

    # Optional symmetric fallback for legacy projects that still sign user
    # access tokens with the HS256 project JWT secret. Leave unset on modern
    # projects that use asymmetric signing keys. Never set this to the
    # service-role key or the anon key.
    supabase_jwt_secret: str | None = None

    # --- Database ---
    # PostgreSQL DSN (Supabase):
    #   postgresql+psycopg://USER:PASSWORD@HOST:PORT/DATABASE
    database_url: str = Field(..., min_length=1)

    # --- CORS ---
    # JSON-encoded list of allowed browser origins, e.g.
    #   CORS_ORIGINS=["http://localhost:3000","http://localhost:5173"]
    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:3000"]
    )

    # --- LLM / OpenRouter ---
    # API key for the OpenRouter hosted provider (https://openrouter.ai).
    # Empty in code so the app still boots (and alembic still runs) without a
    # key; the LLM service factory raises a clear error when it is used
    # without one.
    openrouter_api_key: str = ""

    # Model served through OpenRouter. Open-weight model used for the MVP;
    # overridable per environment via OPENROUTER_MODEL.
    openrouter_model: str = "qwen/qwen3-32b"

    # OpenAI-compatible base URL. Points at OpenRouter by default; change it
    # to any OpenAI-compatible endpoint for local testing.
    openrouter_base_url: str = "https://openrouter.ai/api/v1"

    # --- Academic Search Providers ---
    # Optional. Semantic Scholar API key for dedicated rate limits (1 RPS).
    # Request at: https://www.semanticscholar.org/product/api#api-key-form
    semantic_scholar_api_key: str = ""

    # Optional. Email for Crossref "polite pool" (higher rate limits, priority).
    crossref_mailto: str = ""

    # --- Dataset Search ---
    # Optional. Hugging Face Hub API token for dataset search.
    # When set, requests are authenticated (higher rate limits).
    huggingface_api_key: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
