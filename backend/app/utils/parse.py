"""Minimal, safe extraction of a Pydantic model from a raw LLM response.

The tool-using agents used to re-send the entire conversation to the model's
structured-output path to obtain a validated result. If the final no-tool
response already contains the requested JSON, validating it locally avoids an
expensive second LLM generation. This module only performs format-shallow,
safe extraction: a direct JSON parse, then a markdown code-fence parse.
Anything richer must fall back to the structured-output LLM path.
"""

import json
import re
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

ModelT = TypeVar("ModelT", bound=BaseModel)

# A markdown code fence, optionally tagged with a language (`` ```json ``).
_CODE_FENCE_RE = re.compile(r"```(?:json)?\s*\n?(.*?)\n?```", re.DOTALL | re.IGNORECASE)


def _extract_candidates(content: str) -> list[str]:
    """Return text candidates that might each be a standalone JSON document."""
    candidates = [content.strip()]
    fence_match = _CODE_FENCE_RE.search(content)
    if fence_match:
        candidates.append(fence_match.group(1).strip())
    return candidates


def extract_and_validate(content: Any, model: type[ModelT]) -> ModelT | None:
    """Validate ``content`` (a raw LLM response) against ``model``.

    Tries, in order:
      1. parse the whole response as JSON;
      2. parse the body of a markdown code fence (`` ```json `` or plain);
    and validates the parsed payload through Pydantic. Returns ``None`` when
    nothing parses or validates, leaving the caller to fall back to a
    structured-output LLM request. This is the strict path only — it never
    normalizes the envelope. Use ``normalize_and_validate`` to also accept
    unambiguous envelope variations. Never fabricates missing fields.
    """
    if not isinstance(content, str) or not content.strip():
        return None

    for candidate in _extract_candidates(content):
        try:
            payload: Any = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        try:
            return model.model_validate(payload)
        except ValidationError:
            continue

    return None