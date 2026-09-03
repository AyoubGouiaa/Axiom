"""Focused tests for deterministic finalization normalization.

Proves that LLM drafts which are VALID but use an unambiguous envelope are
recovered locally (no structured fallback), while genuinely ambiguous or
incomplete output still triggers the fallback. Uses the unmodified production
schemas and the real ``normalize_and_validate`` helper through the real agent
finalization paths (test_agents_finalization mixin covers the strict path).

New rules under test (proven necessary by forensic runs):
  * Knowledge:  ``{"ResearchResult": [...]}``  ==  ``{"papers": [...]}``
  * Dataset:    bare ``[...]`` array            ==  ``{"datasets": [...]}``
  * Architecture: ``{"candidates": [...]}`` only is NOT accepted (missing
    ``selected_architecture`` + ``selection_reason``) -> fallback, no fabrication.
"""

import asyncio
import json
import unittest

from langchain_core.messages import AIMessage

from app.agents.architecture import ArchitectureAgent
from app.agents.dataset import DatasetAgent
from app.agents.knowledge import KnowledgeAgent
from app.schemas.architecture import ArchitectureCandidate, ArchitectureResult
from app.schemas.dataset import DatasetResult
from app.schemas.research import ResearchResult
from app.utils.normalize import normalize_and_validate


def _run(coro):
    return asyncio.run(coro)


class _FakeModel:
    def __init__(self, response):
        self._response = response
        self.calls = 0

    async def ainvoke(self, messages):
        self.calls += 1
        return self._response


def _paper_json():
    return {
        "title": "Attention Is All You Need",
        "authors": ["Vaswani", "Shazeer"],
        "url": "https://arxiv.org/abs/1706.03762",
        "source_type": "conference",
        "summary": "Transformer paper.",
        "findings": ["Self-attention works."],
        "relevance": "Core architecture.",
    }


def _dataset_json():
    return {
        "name": "IMDB",
        "provider": "Stanford",
        "url": "https://huggingface.co/datasets/stanfordnlp/imdb",
        "description": "Movie reviews.",
        "use_case": "Sentiment analysis.",
        "domain": "NLP",
        "characteristics": ["labeled"],
        "relevance": "Directly relevant.",
    }


def _arch_candidate():
    return {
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


class NormalizationHelperTest(unittest.TestCase):
    """Direct tests of normalize_and_validate against the proven draft shapes."""

    def test_knowledge_wrapped_envelope_recovers(self):
        draft = {"ResearchResult": [_paper_json()]}
        result = normalize_and_validate(json.dumps(draft), ResearchResult)
        self.assertIsInstance(result, ResearchResult)
        self.assertEqual(len(result.papers), 1)
        self.assertEqual(result.papers[0].title, "Attention Is All You Need")

    def test_knowledge_direct_papers_recovers(self):
        draft = {"papers": [_paper_json()]}
        result = normalize_and_validate(json.dumps(draft), ResearchResult)
        self.assertEqual(len(result.papers), 1)

    def test_knowledge_wrong_inner_type_falls_back(self):
        # Wrapper key is right but payload is not a papers list -> None (ambiguity).
        draft = {"ResearchResult": {"not": "a list"}}
        self.assertIsNone(normalize_and_validate(json.dumps(draft), ResearchResult))

    def test_dataset_bare_array_recovers(self):
        draft = [_dataset_json()]
        result = normalize_and_validate(json.dumps(draft), DatasetResult)
        self.assertIsInstance(result, DatasetResult)
        self.assertEqual(result.datasets[0].name, "IMDB")

    def test_dataset_wrapped_recovers(self):
        draft = {"datasets": [_dataset_json()]}
        result = normalize_and_validate(json.dumps(draft), DatasetResult)
        self.assertEqual(result.datasets[0].name, "IMDB")

    def test_dataset_bare_array_with_garbage_inside_falls_back(self):
        draft = [1, 2, 3]
        self.assertIsNone(normalize_and_validate(json.dumps(draft), DatasetResult))

    def test_architecture_only_candidates_not_accepted(self):
        # Complete candidates but missing selected_architecture/selection_reason:
        # must NOT be fabricated; normalize must return None so fallback runs.
        draft = {"candidates": [_arch_candidate()]}
        self.assertIsNone(normalize_and_validate(json.dumps(draft), ArchitectureResult))

    def test_architecture_complete_recovers(self):
        cand = _arch_candidate()
        draft = {
            "candidates": [cand],
            "selected_architecture": cand,
            "selection_reason": "Best fit.",
        }
        result = normalize_and_validate(json.dumps(draft), ArchitectureResult)
        self.assertIsInstance(result, ArchitectureResult)
        self.assertEqual(result.selected_architecture.style, "layered")

    def test_ambiguous_multi_key_dict_falls_back(self):
        draft = {"ResearchResult": [_paper_json()], "extra": "surprise"}
        self.assertIsNone(normalize_and_validate(json.dumps(draft), ResearchResult))

    def test_malformed_falls_back(self):
        self.assertIsNone(normalize_and_validate("not json at all", ResearchResult))
        self.assertIsNone(normalize_and_validate(None, ResearchResult))
        self.assertIsNone(normalize_and_validate("", ResearchResult))

    def test_knowledge_source_type_synonym_recovers(self):
        # A single invalid enum member (e.g. the model writes "dataset" for a
        # data-oriented paper) must not defeat local finalization. It maps only
        # via the deterministic synonym rule and is re-validated against the
        # frozen enum.
        paper = _paper_json()
        paper["source_type"] = "dataset"
        draft = {"papers": [paper, _paper_json()]}
        result = normalize_and_validate(json.dumps(draft), ResearchResult)
        self.assertIsInstance(result, ResearchResult)
        self.assertEqual(len(result.papers), 2)
        self.assertEqual(result.papers[0].source_type.value, "other")
        self.assertEqual(result.papers[1].source_type.value, "conference")

    def test_knowledge_unknown_enum_no_synonym_falls_back(self):
        # An enum value with NO known synonym must stay unresolved so the
        # structured fallback (not a guess) handles it.
        paper = _paper_json()
        paper["source_type"] = "glorp"
        draft = {"papers": [paper]}
        self.assertIsNone(normalize_and_validate(json.dumps(draft), ResearchResult))

    def test_missing_required_field_still_falls_back(self):
        # Enum synonyms must not mask real missing-field errors.
        paper = _paper_json()
        paper.pop("findings")
        draft = {"papers": [paper]}
        self.assertIsNone(normalize_and_validate(json.dumps(draft), ResearchResult))


class KnowledgeNormalizeAgentTest(unittest.TestCase):
    def test_wrapped_envelope_no_fallback(self):
        agent = KnowledgeAgent()
        agent.model = _FakeModel(
            AIMessage(content=json.dumps({"ResearchResult": [_paper_json()]}))
        )
        agent.structured_model = _FakeModel(None)
        result = _run(agent.run("sentiment analysis of movie reviews"))
        self.assertIsInstance(result, ResearchResult)
        self.assertEqual(agent.structured_model.calls, 0)
        self.assertEqual(len(result.papers), 1)


class DatasetNormalizeAgentTest(unittest.TestCase):
    def test_bare_array_no_fallback(self):
        agent = DatasetAgent()
        agent.model = _FakeModel(AIMessage(content=json.dumps([_dataset_json()])))
        agent.structured_model = _FakeModel(None)
        result = _run(agent.run("sentiment analysis of movie reviews"))
        self.assertIsInstance(result, DatasetResult)
        self.assertEqual(agent.structured_model.calls, 0)
        self.assertEqual(len(result.datasets), 1)

    def test_wrapped_no_fallback(self):
        agent = DatasetAgent()
        agent.model = _FakeModel(AIMessage(content=json.dumps({"datasets": [_dataset_json()]})))
        agent.structured_model = _FakeModel(None)
        result = _run(agent.run("sentiment analysis of movie reviews"))
        self.assertEqual(agent.structured_model.calls, 0)
        self.assertEqual(len(result.datasets), 1)


class ArchitectureNormalizeAgentTest(unittest.TestCase):
    def _empty_result(self):
        empty = ArchitectureCandidate(
            style="unknown", overview="empty", components=[], data_flow=[], decisions=[]
        )
        return ArchitectureResult(
            candidates=[empty],
            selected_architecture=empty,
            selection_reason="fallback",
        )

    def test_only_candidates_triggers_fallback(self):
        # No fabrication: incomplete (candidates-only) draft must go to fallback.
        from app.agents.architecture import ArchitectureContext

        agent = ArchitectureAgent()
        agent.model = _FakeModel(
            AIMessage(content=json.dumps({"candidates": [_arch_candidate()]}))
        )
        expected = self._empty_result()
        agent.structured_model = _FakeModel(expected)
        result = _run(agent.run(ArchitectureContext(idea="x")))
        self.assertIs(result, expected)
        self.assertEqual(agent.structured_model.calls, 1)

    def test_architecture_uses_normalize_not_strict_extract(self):
        # Sanity: the agent now imports normalize_and_validate.
        import app.agents.architecture.agent as mod

        self.assertEqual(mod.normalize_and_validate, normalize_and_validate)


if __name__ == "__main__":
    unittest.main()