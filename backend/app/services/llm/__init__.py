"""LLM model construction boundary.

``get_chat_model()`` is the single entry point the rest of the backend uses to
obtain its chat model. It hides which provider/model is configured; callers only
use the returned LangChain ``BaseChatModel`` (``bind_tools``,
``with_structured_output``, ``ainvoke``). Provider-specific knowledge lives in
``factory.py`` and never leaks into agents.
"""

from .base import LLMError
from .factory import get_chat_model

__all__ = ["LLMError", "get_chat_model"]
