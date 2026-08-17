"""OpenRouter-backed LLM client.

OpenRouter exposes an OpenAI-compatible API, so this client wraps the official
``openai`` SDK (``AsyncOpenAI``) pointed at OpenRouter's base URL. The model
and endpoint come from settings, keeping the rest of AXIOM provider-agnostic.

Structured output uses the SDK's ``parse()`` path (``response_format`` of type
``json_schema``), which OpenRouter serves for ``qwen/qwen3-32b``. The SDK
converts the caller's Pydantic schema into a strict JSON schema, sends it as
``response_format``, then parses and validates the reply back into the schema
type. The provider never knows about domain concepts — it only receives a
Pydantic schema and produces validated output for it.
"""

from typing import TypeVar

from openai import AsyncOpenAI, OpenAIError
from pydantic import BaseModel, ValidationError

from .base import ChatMessage, LLMError

T = TypeVar("T", bound=BaseModel)


class OpenRouterLLMClient:
    """Chat completions through OpenRouter via the OpenAI-compatible API."""

    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        base_url: str,
    ) -> None:
        self._model = model
        self._client = AsyncOpenAI(api_key=api_key, base_url=base_url)

    async def complete(self, messages: list[ChatMessage]) -> str:
        """Send ``messages`` and return the assistant's text reply.

        Raises ``LLMError`` on any SDK failure (auth, network, provider) or
        when the response carries no text.
        """
        try:
            response = await self._client.chat.completions.create(
                model=self._model,
                messages=messages,
            )
        except OpenAIError as exc:
            raise LLMError(f"OpenRouter request failed: {exc}") from exc

        if not response.choices or not response.choices[0].message.content:
            raise LLMError("OpenRouter returned an empty response")

        return response.choices[0].message.content

    async def complete_structured(
        self,
        messages: list[ChatMessage],
        response_model: type[T],
    ) -> T:
        """Send ``messages`` and return validated output matching ``response_model``.

        The reply is parsed and validated against the schema by the SDK
        (``parse()``). Raises ``LLMError`` on any SDK failure, on empty or
        unparseable output, or when the reply fails schema validation.
        """
        try:
            response = await self._client.chat.completions.parse(
                model=self._model,
                messages=messages,
                response_format=response_model,
            )
        except OpenAIError as exc:
            raise LLMError(f"OpenRouter structured request failed: {exc}") from exc
        except ValidationError as exc:
            raise LLMError(
                f"OpenRouter reply failed validation against {response_model.__name__}: {exc}"
            ) from exc

        if not response.choices or response.choices[0].message.parsed is None:
            raise LLMError("OpenRouter returned an empty or unparseable structured response")

        return response.choices[0].message.parsed
