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

    # Clock-skew leeway (seconds) applied to the JWT time claims when
    # verifying Supabase access tokens. Tokens are accepted up to this many
    # seconds BEFORE their declared ``iat``/``nbf`` (covers the local backend
    # clock running a little behind the Supabase Auth server) and, as a direct
    # consequence of PyJWT's leeway, up to this many seconds AFTER ``exp``.
    # This is a small, explicit tolerance — it is NOT a bypass: validation of
    # ``iat``, ``nbf`` and ``exp`` stays enabled, and any token claiming a
    # time further in the future (real clock drift) is still rejected.
    # Keep this at the smallest value that reliably covers local clock skew
    # (default 30s ≈ industry-standard margin). Prefer synchronising the host
    # clock (NTP) over raising it.
    supabase_jwt_leeway: int = 30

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

    # --- LLM ---
    # Provider-neutral selection consumed by the LLM factory (agents never
    # read provider-specific settings directly). ``llm_provider`` selects the
    # active provider (Ollama, Google, OpenRouter or Groq).
    llm_provider: Literal["ollama", "google", "openrouter", "groq"] = "ollama"

    # Neutral model selector. When empty, the factory falls back to the active
    # provider's own model setting (e.g. ``ollama_model``) for backward
    # compatibility.
    llm_model: str = ""

    # Neutral model parameters shared across providers.
    llm_temperature: float = 0.2
    llm_max_tokens: int = 8192

    # --- Ollama ---
    # Base URL of the local Ollama server. No API key required.
    ollama_base_url: str = "http://localhost:11434"

    # Model served through the local Ollama server.
    ollama_model: str = "qwen3:8b"

    # Context window (num_ctx) explicitly requested from the local Ollama
    # server. Ollama's server default is 4096, which AXIOM agent inputs
    # routinely exceed, silently truncating large contexts and causing
    # structured-output failures. 16384 keeps the largest agent prompt safe
    # but pushes the 7.8 GB qwen3:8b model past the 8 GB VRAM of the RTX 4060
    # Laptop GPU, forcing partial CPU offload and slow eval (8-24 tok/s).
    # 8192 keeps the largest recomposed follow-up prompts (~7.6k tokens) safe
    # while holding the model 100% on GPU (~6.2 GB, ~47 tok/s), roughly 2x
    # faster eval. Set higher (e.g. 16384) only if VRAM grows.
    ollama_num_ctx: int = 8192

    # --- Google Gemini ---
    # API key for the Google Gemini API (https://aistudio.google.com).
    # Empty in code so the app still boots without a key; the LLM service
    # factory raises a clear error when the Google provider is used without one.
    gemini_api_key: str = ""

    # Model served through Google Gemini.
    gemini_model: str = "gemini-2.5-flash"

    # --- OpenRouter ---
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

    # --- Groq ---
    # API key for the Groq Cloud provider (https://console.groq.com).
    # Empty in code so the app still boots without a key; the factory raises a
    # clear error when the Groq provider is used without one.
    groq_api_key: str = ""

    # Model served through Groq Cloud.
    groq_model: str = "qwen/qwen3.6-27b"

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

    # --- Architecture Search ---
    # Optional. GitHub personal access token for repository search.
    # When set, requests are authenticated (higher rate limits).
    github_api_token: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
