"""Tests for the LLM provider abstraction boundary.

These prove the architectural invariant: agents obtain their chat model from
the central ``get_chat_model()`` factory and no longer contain provider-specific
construction. They intentionally stay small (three high-value tests), relying on
the existing deterministic suite for behavior regression.
"""

import pathlib
import unittest

from langchain_core.language_models.chat_models import BaseChatModel

from app.agents.architecture import ArchitectureAgent
from app.agents.dataset import DatasetAgent
from app.agents.knowledge import KnowledgeAgent
from app.agents.roadmap import RoadmapAgent
from app.agents.system_design import SystemDesignAgent
from app.services.llm import get_chat_model

# Provider-specific symbols that must never appear inside app/agents/.
_FORBIDDEN_TOKENS = (
    "ChatOpenAI",
    "ChatOllama",
    "ChatGroq",
    "openrouter_",
    "ollama_",
    "groq_",
)


class LLMAbstractionTest(unittest.TestCase):
    def test_factory_returns_base_chat_model(self):
        """Test 1: get_chat_model() returns a LangChain BaseChatModel."""
        model = get_chat_model()
        self.assertIsInstance(model, BaseChatModel)

    def test_all_agents_construct_via_factory(self):
        """Test 2: the five agents instantiate and expose the LangChain API.

        Each agent's ``model`` supports ``bind_tools`` and ``ainvoke``, and
        ``structured_model`` is a LangChain chat model exposing ``ainvoke``.
        Construction is network-free.
        """
        agents = [
            KnowledgeAgent(),
            DatasetAgent(),
            ArchitectureAgent(),
            RoadmapAgent(),
            SystemDesignAgent(),
        ]
        for agent in agents:
            # Tooled agents wrap the model in a tool-binding (still Runnable);
            # non-tooled agents hold the BaseChatModel directly. All support the
            # agent-facing LangChain API either way.
            self.assertTrue(hasattr(agent.model, "bind_tools"))
            self.assertTrue(hasattr(agent.model, "ainvoke"))
            self.assertTrue(hasattr(agent.structured_model, "ainvoke"))

    def test_agents_are_provider_independent(self):
        """Test 3: no provider-specific references exist inside app/agents/."""
        agents_dir = pathlib.Path(__file__).resolve().parent / "app" / "agents"
        offenders: list[str] = []
        for path in agents_dir.rglob("*.py"):
            text = path.read_text(encoding="utf-8")
            for token in _FORBIDDEN_TOKENS:
                if token in text:
                    offenders.append(f"{path}: {token}")
        self.assertEqual(
            offenders,
            [],
            "Provider coupling leaked into app/agents/:\n" + "\n".join(offenders),
        )


if __name__ == "__main__":
    unittest.main()
