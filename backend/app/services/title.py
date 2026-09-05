"""LLM-powered project title generation.

Generates a concise, meaningful project title (max 4 words) from a user's raw
project idea using the shared LLM factory (``app.services.llm.get_chat_model``).
This is intentionally a best-effort helper: any failure (provider error, timeout,
empty or invalid output) returns ``None`` so the caller can fall back to deriving
the title from the idea itself — a title string must never block or break project
creation.
"""

from __future__ import annotations

import asyncio
import re
import logging

from langchain_core.messages import HumanMessage

from app.services.llm import get_chat_model

logger = logging.getLogger(__name__)

# Hard ceiling on how long a single title-generation call may take. A project
# must be created promptly even if the local LLM is slow or unavailable. Set to
# ~2x the observed local-model latency (~14-16s) so the LLM title usually
# succeeds while a hung call still falls back deterministically.
_TITLE_TIMEOUT_SECONDS = 30.0

# Titles are capped at 4 words (per the product requirement).
_MAX_WORDS = 4


def _normalize_title(raw: str) -> str | None:
    """Validate and normalize an LLM title, or return ``None`` if it is unusable.

    Rules:
      - strip surrounding whitespace / quotes / trailing punctuation
      - collapse internal whitespace
      - remove leading stopwords that the model may echo back
      - require exactly 1..=``_MAX_WORDS`` words and at least one letter
    """
    text = raw.strip().strip('"\'“”‘’').strip()
    text = re.sub(r"[.!?]+$", "", text).strip()
    text = re.sub(r"\s+", " ", text).strip()

    if not text:
        return None

    words = text.split()
    if not 1 <= len(words) <= _MAX_WORDS:
        return None

    # Drop a leading "Title:" or similar label the model may have included.
    lowered = text.lower()
    for prefix in ("title:", "project:", "idea:"):
        if lowered.startswith(prefix):
            text = text[len(prefix):].strip()
            words = text.split()
            break

    if not text or not 1 <= len(words) <= _MAX_WORDS:
        return None

    if not any(ch.isalpha() for ch in text):
        return None

    return text


async def generate_project_title(idea: str) -> str | None:
    """Return a generated project title (max 4 words), or ``None`` on failure.

    ``None`` signals "use the fallback" — never raises to the caller.
    """
    idea_text = (idea or "").strip()
    if not idea_text:
        return None

    prompt = (
        "Generate a concise, meaningful project title of at most 4 words for the "
        "following project idea. Return ONLY the title — no explanation, no "
        "punctuation, no quotes, and no label.\n\n"
        f"Project idea: {idea_text}"
    )

    try:
        model = get_chat_model()
        response = await asyncio.wait_for(
            model.ainvoke([HumanMessage(content=prompt)]),
            timeout=_TITLE_TIMEOUT_SECONDS,
        )
        content = response.content
        if isinstance(content, list):
            parts = [getattr(c, "text", None) or str(c) for c in content]
            content = " ".join(p for p in parts if p)
        if not isinstance(content, str):
            content = str(content)

        title = _normalize_title(content)
        if title is None:
            logger.warning("LLM title rejected (invalid/empty): %r", content[:80])
            return None
        return title

    except asyncio.TimeoutError:
        logger.warning("LLM title generation timed out (%.0fs)", _TITLE_TIMEOUT_SECONDS)
        return None
    except Exception as exc:  # noqa: BLE001 - best-effort, caller falls back
        logger.warning("LLM title generation failed: %s: %s", type(exc).__name__, exc)
        return None
