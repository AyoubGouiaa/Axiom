"""LLM abstraction for AXIOM.

Phase 1 defines a single provider-agnostic interface plus an error type.
Phase 2 adds structured output: any caller (routers, future agents) can pass
its own Pydantic response schema and receive a validated instance back.
Providers implement ``LLMClient.complete()`` and ``complete_structured()``;
everything above the service layer depends only on this protocol, so swapping
the model or provider never touches callers.
"""

from typing import Protocol, TypeVar

from pydantic import BaseModel

# A chat message as ``{"role": "system"|"user"|"assistant", "content": str}``.
ChatMessage = dict[str, str]

# Generic bound to Pydantic so ``complete_structured`` returns the caller's
# exact schema type, validated, never a raw dict.
T = TypeVar("T", bound=BaseModel)


class LLMError(Exception):
    """Raised when an LLM call fails (config, network, provider, response)."""


class LLMClient(Protocol):
    """Chat-completion interface. Implementations are async."""

    async def complete(self, messages: list[ChatMessage]) -> str:
        """Send chat messages and return the assistant's text reply."""
        ...

    async def complete_structured(
        self,
        messages: list[ChatMessage],
        response_model: type[T],
    ) -> T:
        """Send chat messages and return a validated ``response_model``.

        The provider must return JSON matching ``response_model``'s schema;
        the result is validated against it before being returned, so callers
        always receive a typed, validated Pydantic instance. Raises
        ``LLMError`` on any failure, including validation mismatches.
        """
        ...
