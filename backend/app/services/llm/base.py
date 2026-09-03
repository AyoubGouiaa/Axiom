"""Shared error type for the LLM layer."""


class LLMError(Exception):
    """Raised when an LLM call fails (config, network, provider, response)."""
