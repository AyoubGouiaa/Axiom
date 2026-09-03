"""Simple LLM model factory.

Agents depend only on what a LangChain ``BaseChatModel`` offers (``bind_tools``,
``with_structured_output``, ``ainvoke``); they never construct or configure a
provider-specific model. This module is the single place that decides which
provider/model is used, based on ``settings.llm_provider``.
"""

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI

from app.core.config import settings
from app.services.llm.base import LLMError

# Provider-specific ceiling on the per-request output budget.
#
# Groq's free tier ("on_demand") caps tokens-per-minute at 8000. AXIOM's agent
# requests are dominated by their *input* (the frozen system prompts plus tool
# schemas push a real tool call to ~6300+ input tokens), and the structured-output
# passes resend the full conversation history. Together these frequently push a
# request past the 8000 free-tier budget regardless of the output cap. Reasoning
# has almost no effect on this figure, so it is disabled
# (``reasoning_effort="none"``) to avoid reserving further budget. 4000 keeps
# isolated/structured calls working on the free tier; the full multi-agent AXIOM
# workflow requires a paid/Dev tier to stay under the per-request TPM limit.
_GROQ_MAX_TOKENS = 4000


def get_chat_model() -> BaseChatModel:
    """Return the configured chat model for the active provider.

    Ollama (local), Google Gemini, OpenRouter (OpenAI-compatible) and Groq
    Cloud are supported. Future providers are added here, behind this same
    boundary. The returned model is a LangChain ``BaseChatModel``; agents bind
    their own tools and structured outputs.
    """
    provider = settings.llm_provider
    if provider == "ollama":
        return ChatOllama(
            model=settings.llm_model or settings.ollama_model,
            base_url=settings.ollama_base_url,
            temperature=settings.llm_temperature,
            num_predict=settings.llm_max_tokens,
            num_ctx=settings.ollama_num_ctx,
        )
    if provider == "google":
        if not settings.gemini_api_key:
            raise LLMError(
                "Google Gemini is not configured. "
                "Set GEMINI_API_KEY in the backend .env."
            )
        return ChatGoogleGenerativeAI(
            model=settings.llm_model or settings.gemini_model,
            api_key=settings.gemini_api_key,
            temperature=settings.llm_temperature,
            max_tokens=settings.llm_max_tokens,
        )
    if provider == "openrouter":
        if not settings.openrouter_api_key:
            raise LLMError(
                "OpenRouter is not configured. "
                "Set OPENROUTER_API_KEY in the backend .env."
            )
        return ChatOpenAI(
            model=settings.llm_model or settings.openrouter_model,
            api_key=settings.openrouter_api_key,
            base_url=settings.openrouter_base_url,
            temperature=settings.llm_temperature,
            max_tokens=settings.llm_max_tokens,
        )
    if provider == "groq":
        if not settings.groq_api_key:
            raise LLMError(
                "Groq is not configured. "
                "Set GROQ_API_KEY in the backend .env."
            )
        return ChatGroq(
            model=settings.llm_model or settings.groq_model,
            groq_api_key=settings.groq_api_key,
            temperature=settings.llm_temperature,
            max_tokens=min(settings.llm_max_tokens, _GROQ_MAX_TOKENS),
            reasoning_format="hidden",
            reasoning_effort="none",
        )
    raise LLMError(f"Unknown LLM provider: {provider!r}")
