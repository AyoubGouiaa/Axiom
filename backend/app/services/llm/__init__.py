"""LLM service layer.

``get_llm_client()`` is the single entry point the rest of the backend uses.
It builds the configured client once per process and fails loudly when the
required configuration is missing. The returned ``LLMClient`` supports both
free-text ``complete()`` (Phase 1) and validated structured output via
``complete_structured(messages, response_model)`` (Phase 2).
"""

from app.core.config import settings

from .base import ChatMessage, LLMClient, LLMError
from .openrouter import OpenRouterLLMClient

__all__ = ["ChatMessage", "LLMClient", "LLMError", "get_llm_client"]

_llm_client: LLMClient | None = None


def get_llm_client() -> LLMClient:
    """Return the process-wide LLM client, built from settings.

    Raises ``LLMError`` when OpenRouter is not configured.
    """
    global _llm_client
    if _llm_client is None:
        api_key = settings.openrouter_api_key
        if not api_key:
            raise LLMError(
                "OpenRouter is not configured. "
                "Set OPENROUTER_API_KEY in the backend .env."
            )
        _llm_client = OpenRouterLLMClient(
            api_key=api_key,
            model=settings.openrouter_model,
            base_url=settings.openrouter_base_url,
        )
    return _llm_client
