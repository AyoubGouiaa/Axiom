"""Verification for the Phase-3 optimizations.

Network-free tests covering:

1. Tool-result compaction — each tool-facing serializer produces payloads that
   are smaller than the raw provider model dump, keep every field the agent
   needs, and drop only low-value raw metadata.
2. Prompt semantic completeness — after condensation, each prompt still
   contains the critical constraints and output contracts it previously
   enforced (guards against accidental semantic loss).
"""

import asyncio
import json
import unittest

from app.agents.architecture.prompt import SYSTEM_PROMPT as ARCH_PROMPT
from app.agents.dataset.prompt import SYSTEM_PROMPT as DATASET_PROMPT
from app.agents.knowledge.prompt import SYSTEM_PROMPT as KNOWLEDGE_PROMPT
from app.agents.roadmap.prompt import SYSTEM_PROMPT as ROADMAP_PROMPT
from app.agents.system_design.prompt import SYSTEM_PROMPT as SD_PROMPT
from app.services.architecture.models import RepoSearchResult
from app.services.dataset.models import DatasetSearchResult
from app.services.search.models import PaperSearchResult
from app.utils.tool_serialization import (
    dataset_to_tool,
    paper_to_tool,
    repo_to_tool,
)


def _paper() -> PaperSearchResult:
    return PaperSearchResult(
        title="Attention Is All You Need",
        authors=["Vaswani, Ashish", "Shazeer, Noam"],
        abstract="We propose the Transformer architecture based on self-attention.",
        publication_date="2017-06-12",
        venue="NeurIPS",
        doi="10.5555/3295222.3295349",
        url="https://arxiv.org/abs/1706.03762",
        source_provider="semantic_scholar",
        citation_count=123456,
        open_access_url="https://arxiv.org/pdf/1706.03762",
        external_ids={"arxiv": "1706.03762"},
    )


def _dataset() -> DatasetSearchResult:
    return DatasetSearchResult(
        name="stanfordnlp/imdb",
        author="stanfordnlp",
        description="Large movie review dataset for binary sentiment classification.",
        tags=["sentiment", "text-classification", "english"],
        downloads=1200000,
        likes=482,
        url="https://huggingface.co/datasets/stanfordnlp/imdb",
        source_provider="huggingface",
        last_modified="2023-05-22T10:11:12",
        gated=False,
        private=False,
    )


def _repo() -> RepoSearchResult:
    return RepoSearchResult(
        name="yolov5",
        full_name="ultralytics/yolov5",
        url="https://github.com/ultralytics/yolov5",
        description="YOLOv5 object detection framework.",
        owner="ultralytics",
        language="Python",
        stars=52000,
        forks=18000,
        topics=["yolo", "object-detection", "pytorch"],
        updated_at="2024-01-01T00:00:00",
        license="AGPL-3.0",
        source_provider="github",
    )


def _payload_size(payload: dict) -> int:
    return len(json.dumps(payload, ensure_ascii=False))


class PaperCompactionTest(unittest.TestCase):
    def test_payload_smaller_than_raw_model_dump(self):
        raw = _paper().model_dump(mode="json")
        compact = paper_to_tool(_paper())
        self.assertLess(
            _payload_size(compact),
            _payload_size(raw),
            f"compact={_payload_size(compact)} vs raw={_payload_size(raw)}",
        )

    def test_useful_fields_present(self):
        c = paper_to_tool(_paper())
        for key in (
            "title", "authors", "abstract", "publication_date", "venue",
            "doi", "url", "source_provider", "citation_count",
        ):
            self.assertIn(key, c)

    def test_low_value_fields_dropped(self):
        c = paper_to_tool(_paper())
        self.assertNotIn("external_ids", c)
        self.assertNotIn("open_access_url", c)


class DatasetCompactionTest(unittest.TestCase):
    def test_payload_smaller_than_raw_model_dump(self):
        raw = _dataset().model_dump(mode="json")
        compact = dataset_to_tool(_dataset())
        self.assertLess(
            _payload_size(compact),
            _payload_size(raw),
            f"compact={_payload_size(compact)} vs raw={_payload_size(raw)}",
        )

    def test_useful_fields_present(self):
        c = dataset_to_tool(_dataset())
        for key in (
            "name", "author", "description", "tags", "downloads",
            "likes", "url", "gated", "private",
        ):
            self.assertIn(key, c)

    def test_low_value_fields_dropped(self):
        c = dataset_to_tool(_dataset())
        self.assertNotIn("last_modified", c)
        self.assertNotIn("source_provider", c)


class RepoCompactionTest(unittest.TestCase):
    def test_payload_smaller_than_raw_model_dump(self):
        raw = _repo().model_dump(mode="json")
        compact = repo_to_tool(_repo())
        self.assertLess(
            _payload_size(compact),
            _payload_size(raw),
            f"compact={_payload_size(compact)} vs raw={_payload_size(raw)}",
        )

    def test_useful_fields_present(self):
        c = repo_to_tool(_repo())
        for key in (
            "name", "url", "description", "owner", "language",
            "stars", "forks", "topics", "license",
        ):
            self.assertIn(key, c)

    def test_low_value_fields_dropped(self):
        c = repo_to_tool(_repo())
        self.assertNotIn("full_name", c)
        self.assertNotIn("updated_at", c)
        self.assertNotIn("source_provider", c)


class PromptSemanticCompletenessTest(unittest.TestCase):
    """Guard the condensed prompts against accidental semantic loss."""

    @staticmethod
    def _fold(text: str) -> str:
        """Normalize away case and line-wrapping so needles survive source wraps."""
        return "".join(text.split()).casefold()

    def _assert_contains(self, haystack: str, needles) -> None:
        hay = self._fold(haystack)
        for needle in needles:
            self.assertIn(
                self._fold(needle),
                hay,
                f"{haystack[:40]!r} lost constraint: {needle!r}",
            )

    def test_roadmap_keeps_all_core_constraints(self):
        self._assert_contains(ROADMAP_PROMPT, (
            "FROZEN",
            "not a research agent",
            "general software-engineering knowledge",
            "priority over completeness",
            "EXACTLY ONE frontend framework",
            "output classes",
            "PostGIS",
            "alternative models",
            "search for datasets again",
            "at least 3",
            "DEFECTIVE",
            "completion criteria",
            "OMIT rather than INVENT",
            "project_goal",
            "phase_number",
            "step_number",
            "DO NOT DESIGN",
            "ONLY SYNTHESIZE AND SEQUENCE",
        ))

    def test_system_design_keeps_all_core_constraints(self):
        self._assert_contains(SD_PROMPT, (
            "classDiagram",
            "no fences",
            "diagram_type",
            '"class"',
            "5-10 meaningful",
            "OMIT rather than INVENT",
            "<|--",
            "*--",
            "o--",
            "..>",
            "cardinality",
            "Roadmap",
            "selected architecture",
            "dataset",
        ))

    def test_architecture_keeps_all_core_constraints(self):
        self._assert_contains(ARCH_PROMPT, (
            "2-4",
            "selected_architecture",
            "selection_reason",
            "components",
            "data_flow",
            "decisions",
            "project fit",
            "implementation difficulty",
            "EXACTLY ONE of those candidates",
            "ArchitectureResult",
        ))

    def test_dataset_keeps_search_policy_and_no_search_redundancy(self):
        # The new policy must still permit re-searching when genuinely needed...
        self._assert_contains(DATASET_PROMPT, ("another search ONLY when genuinely needed",))
        # ...while discouraging semantically overlapping queries.
        self._assert_contains(
            DATASET_PROMPT, ("never re-run a query that is semantically the same",)
        )
        # Core dataset constraints survive.
        self._assert_contains(DATASET_PROMPT, (
            "search_datasets",
            "Hugging Face Hub search is keyword-based",
            "No fabrication",
            "Empty results",
            "DatasetResult",
        ))

    def test_knowledge_keeps_core_constraints(self):
        self._assert_contains(KNOWLEDGE_PROMPT, (
            "search_papers",
            "Semantic Scholar",
            "two or three well-crafted searches",
            "ResearchResult",
            "never fabricate",
        ))


class ToolFunctionTest(unittest.TestCase):
    """The real tool wrappers (search_papers/search_datasets/search_architecture)
    must still produce valid, compact JSON when their services succeed."""

    @staticmethod
    def _service(result):
        class _FakeService:
            async def search(self, query, *, limit=10):
                return [result]
        return _FakeService()

    def test_search_papers_tool_returns_compact_valid_json(self):
        from unittest.mock import patch

        from app.agents.knowledge import tools as knowledge_tools

        with patch.object(
            knowledge_tools, "get_academic_search_service", return_value=self._service(_paper())
        ):
            raw = asyncio.run(knowledge_tools.search_papers.ainvoke({"query": "transformers"}))
        payload = json.loads(raw)
        self.assertIn("results", payload)
        self.assertEqual(len(payload["results"]), 1)
        item = payload["results"][0]
        self.assertEqual(item["title"], "Attention Is All You Need")
        self.assertIn("abstract", item)
        self.assertNotIn("external_ids", item)

    def test_search_datasets_tool_returns_compact_valid_json(self):
        from unittest.mock import patch

        from app.agents.dataset import tools as dataset_tools

        with patch.object(
            dataset_tools, "get_dataset_search_service", return_value=self._service(_dataset())
        ):
            raw = asyncio.run(dataset_tools.search_datasets.ainvoke({"query": "imdb"}))
        payload = json.loads(raw)
        self.assertIn("results", payload)
        self.assertEqual(len(payload["results"]), 1)
        item = payload["results"][0]
        self.assertEqual(item["name"], "stanfordnlp/imdb")
        self.assertIn("url", item)
        self.assertNotIn("last_modified", item)

    def test_search_architecture_tool_returns_compact_valid_json(self):
        from unittest.mock import patch

        from app.agents.architecture import tools as architecture_tools

        with patch.object(
            architecture_tools, "get_architecture_search_service", return_value=self._service(_repo())
        ):
            raw = asyncio.run(
                architecture_tools.search_architecture.ainvoke({"query": "yolov5"})
            )
        payload = json.loads(raw)
        self.assertIn("results", payload)
        self.assertEqual(len(payload["results"]), 1)
        item = payload["results"][0]
        self.assertEqual(item["name"], "yolov5")
        self.assertIn("stars", item)
        self.assertNotIn("full_name", item)


if __name__ == "__main__":
    unittest.main()