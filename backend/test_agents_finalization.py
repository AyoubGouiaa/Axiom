"""Targeted finalization-path tests for the tool-using agents.

These network-free tests remove the LLM from the equation (agents' ``model``
and ``structured_model`` are replaced with deterministic fakes) and prove the
new finalization flow end to end:

* Case 1 — final tool-loop response contains valid schema JSON:
  local parse succeeds, NO second LLM call.
* Case 2 — valid JSON inside a markdown code fence:
  extraction + Pydantic validation succeeds, NO second LLM call.
* Case 3 — malformed final response:
  local parsing fails, the existing structured-output fallback is invoked.
* Case 4 — required fields missing / wrong types:
  Pydantic validation fails, the structured fallback is invoked.

The output types asserted below are the unmodified production schemas
(``ResearchResult``, ``DatasetResult``, ``ArchitectureResult``).
"""

import asyncio
import json
import unittest

from langchain_core.messages import AIMessage

from app.agents.architecture import ArchitectureAgent, ArchitectureContext
from app.agents.dataset import DatasetAgent
from app.agents.knowledge import KnowledgeAgent
from app.schemas.architecture import ArchitectureCandidate, ArchitectureResult
from app.schemas.dataset import DatasetResult
from app.schemas.research import ResearchResult
from app.utils.parse import extract_and_validate


def _run(coro):
    return asyncio.run(coro)


class _FakeModel:
    """Deterministic stand-in for an agent's ``model`` / ``structured_model``."""

    def __init__(self, response):
        self._response = response
        self.calls = 0

    async def ainvoke(self, messages):
        self.calls += 1
        if isinstance(self._response, Exception):
            raise self._response
        return self._response


# --- Schema-shaped fixtures (mirror the unmodified Pydantic contracts) ---


def _paper_json() -> dict:
    return {
        "title": "Attention Is All You Need",
        "authors": ["Vaswani", "Shazeer"],
        "url": "https://arxiv.org/abs/1706.03762",
        "source_type": "conference",
        "summary": "Transformer paper.",
        "findings": ["Self-attention works."],
        "relevance": "Core architecture.",
    }


def _research_result_json() -> dict:
    return {"papers": [_paper_json()]}


def _dataset_result_json() -> dict:
    return {
        "datasets": [
            {
                "name": "IMDB",
                "provider": "Stanford",
                "url": "https://huggingface.co/datasets/stanfordnlp/imdb",
                "description": "Movie reviews.",
                "use_case": "Sentiment analysis.",
                "domain": "NLP",
                "characteristics": ["labeled"],
                "relevance": "Directly relevant.",
            }
        ]
    }


def _architecture_result_json() -> dict:
    candidate = {
        "style": "layered",
        "overview": "Layered monolith.",
        "components": [
            {
                "name": "API",
                "layer": "backend",
                "responsibility": "Serves requests.",
                "technologies": ["FastAPI"],
                "communicates_with": [],
            }
        ],
        "data_flow": ["Frontend -> API -> DB"],
        "decisions": [{"decision": "use FastAPI", "tradeoffs": ["complexity"]}],
    }
    return {
        "candidates": [candidate],
        "selected_architecture": candidate,
        "selection_reason": "Best fit for a PFE project.",
    }


class _AgentCaseMixin:
    """Shared Case-1..4 assertions, parameterized by agent + schema fixture."""

    def _make_agent(self):
        raise NotImplementedError

    def _valid_json(self) -> dict:
        raise NotImplementedError

    def _run_agent(self, agent):
        raise NotImplementedError

    def _empty_result(self):
        raise NotImplementedError

    def _schema(self):
        raise NotImplementedError

    def test_case1_direct_json_no_second_call(self):
        agent = self._make_agent()
        agent.model = _FakeModel(AIMessage(content=json.dumps(self._valid_json())))
        agent.structured_model = _FakeModel(None)
        result = _run(self._run_agent(agent))
        self.assertIsInstance(result, self._schema())
        self.assertEqual(agent.structured_model.calls, 0)

    def test_case2_fenced_json_no_second_call(self):
        agent = self._make_agent()
        fenced = "```json\n" + json.dumps(self._valid_json()) + "\n```"
        agent.model = _FakeModel(AIMessage(content=fenced))
        agent.structured_model = _FakeModel(None)
        result = _run(self._run_agent(agent))
        self.assertIsInstance(result, self._schema())
        self.assertEqual(agent.structured_model.calls, 0)

    def test_case3_malformed_triggers_fallback(self):
        agent = self._make_agent()
        agent.model = _FakeModel(
            AIMessage(content="I could not produce structured output for this topic.")
        )
        expected = self._empty_result()
        agent.structured_model = _FakeModel(expected)
        result = _run(self._run_agent(agent))
        self.assertIs(result, expected)
        self.assertEqual(agent.structured_model.calls, 1)

    def test_case4_missing_fields_triggers_fallback(self):
        agent = self._make_agent()
        bad = self._incomplete_json()
        agent.model = _FakeModel(AIMessage(content=json.dumps(bad)))
        expected = self._empty_result()
        agent.structured_model = _FakeModel(expected)
        result = _run(self._run_agent(agent))
        self.assertIs(result, expected)
        self.assertEqual(agent.structured_model.calls, 1)

    def test_structured_fallback_failure_returns_empty(self):
        agent = self._make_agent()
        agent.model = _FakeModel(
            AIMessage(content="I could not produce structured output for this topic.")
        )
        agent.structured_model = _FakeModel(RuntimeError("provider down"))
        result = _run(self._run_agent(agent))
        self.assertIsInstance(result, self._schema())
        self.assertEqual(agent.structured_model.calls, 1)


class KnowledgeFinalizationTest(_AgentCaseMixin, unittest.TestCase):
    def _schema(self):
        return ResearchResult

    def _make_agent(self):
        return KnowledgeAgent()

    def _run_agent(self, agent):
        return agent.run("binary sentiment analysis of movie reviews")

    def _empty_result(self):
        return ResearchResult(papers=[])

    def _valid_json(self):
        return _research_result_json()

    def _incomplete_json(self):
        return {"papers": [{"title": "missing nearly every required field"}]}


class DatasetFinalizationTest(_AgentCaseMixin, unittest.TestCase):
    def _schema(self):
        return DatasetResult

    def _make_agent(self):
        return DatasetAgent()

    def _run_agent(self, agent):
        return agent.run("binary sentiment analysis of movie reviews")

    def _empty_result(self):
        return DatasetResult(datasets=[])

    def _valid_json(self):
        return _dataset_result_json()

    def _incomplete_json(self):
        return {"datasets": [{"name": "nope", "url": 42}]}


class ArchitectureFinalizationTest(_AgentCaseMixin, unittest.TestCase):
    def _schema(self):
        return ArchitectureResult

    def _make_agent(self):
        return ArchitectureAgent()

    def _run_agent(self, agent):
        return agent.run(ArchitectureContext(idea="a PFE project idea"))

    def _empty_result(self):
        empty = ArchitectureCandidate(
            style="unknown",
            overview="empty",
            components=[],
            data_flow=[],
            decisions=[],
        )
        return ArchitectureResult(
            candidates=[empty],
            selected_architecture=empty,
            selection_reason="fallback",
        )

    def _valid_json(self):
        return _architecture_result_json()

    def _incomplete_json(self):
        return {"candidates": [], "selected_architecture": "x"}


class ParseHelperTest(unittest.TestCase):
    def test_direct_json(self):
        result = extract_and_validate(json.dumps(_research_result_json()), ResearchResult)
        self.assertIsInstance(result, ResearchResult)
        self.assertEqual(result.papers[0].title, "Attention Is All You Need")

    def test_json_language_fence(self):
        payload = json.dumps(_research_result_json())
        content = "Here is the result:\n```json\n" + payload + "\n```"
        result = extract_and_validate(content, ResearchResult)
        self.assertIsInstance(result, ResearchResult)

    def test_plain_fence(self):
        payload = json.dumps(_dataset_result_json())
        content = "```\n" + payload + "\n```"
        result = extract_and_validate(content, DatasetResult)
        self.assertIsInstance(result, DatasetResult)
        self.assertEqual(result.datasets[0].name, "IMDB")

    def test_non_string_content_returns_none(self):
        self.assertIsNone(extract_and_validate(None, ResearchResult))
        self.assertIsNone(extract_and_validate({"content": "x"}, ResearchResult))
        self.assertIsNone(extract_and_validate("", ResearchResult))

    def test_garbage_returns_none(self):
        self.assertIsNone(
            extract_and_validate("no json here at all", ResearchResult)
        )
        self.assertIsNone(
            extract_and_validate("```python\nprint(1)\n```", ResearchResult)
        )

    def test_wrong_types_fail_validation(self):
        self.assertIsNone(
            extract_and_validate('{"papers": "not-a-list"}', ResearchResult)
        )


if __name__ == "__main__":
    unittest.main()