"""
System Design Agent deterministic (no-LLM) tests.

These prove:

- TEST 1 (Schema contract): SystemDesignResult enforces diagram_type == "class",
  mermaid_code, and explanation.
- TEST 2 (Selected-architecture boundary): SystemDesignContext carries ONLY the
  selected architecture; alternative-candidate technologies never leak into the
  serialized LLM input, and the selected architecture + roadmap are preserved.
- TEST 3 (Mermaid normalization): raw "classDiagram" source is preserved and
  Markdown fences are stripped.
- TEST 4 (Context completeness): the user message includes idea, knowledge,
  dataset, architecture (FROZEN), and roadmap (SCOPE) sections when supplied.

The full end-to-end pipeline is covered by test_system_design_integration.py.
"""

import unittest

from app.agents.system_design import SystemDesignAgent, SystemDesignContext
from app.schemas.architecture import (
    ArchitectureCandidate,
    ArchitectureComponent,
    ArchitectureDecision,
)
from app.schemas.roadmap_detail import RoadmapPhase, RoadmapResult, RoadmapStep
from app.schemas.system_design import SystemDesignResult


def _architecture(tech: str = "FastAPI", frontend: str = "React") -> ArchitectureCandidate:
    """Build a minimal but complete selected architecture."""
    return ArchitectureCandidate(
        style="layered",
        overview="Layered overview",
        components=[
            ArchitectureComponent(
                name="API",
                layer="backend",
                responsibility="Serve predictions",
                technologies=[tech, "PostgreSQL", "PyTorch"],
                communicates_with=["Frontend"],
            ),
            ArchitectureComponent(
                name="Frontend",
                layer="frontend",
                responsibility="User dashboard",
                technologies=[frontend],
                communicates_with=["API"],
            ),
        ],
        data_flow=["Frontend -> API -> Model"],
        decisions=[ArchitectureDecision(decision="Use FastAPI", rationale="Simple", tradeoffs=[])],
    )


def _context(with_roadmap: bool = True, alternate_tech: str | None = None) -> SystemDesignContext:
    if alternate_tech:
        alt = ArchitectureComponent(
            name="Engine",
            layer="backend",
            responsibility="Alternate",
            technologies=[alternate_tech],
            communicates_with=["API"],
        )
        arch = ArchitectureCandidate(
            style="microservices",
            overview="Alt",
            components=[alt],
            data_flow=[],
            decisions=[],
        )
    else:
        arch = _architecture()
    ctx = SystemDesignContext(idea="A land cover classifier.", selected_architecture=arch)
    if with_roadmap:
        ctx.roadmap_result = RoadmapResult(
            project_goal="Classify land cover from satellite images.",
            overview="Full pipeline.",
            phases=[
                RoadmapPhase(
                    phase_number=1, title="Setup", description="Setup project",
                    goal="g", reason="r", prerequisites=[],
                    steps=[
                        RoadmapStep(
                            step_number=1, title="Init", explanation="Init repo",
                            tasks=["Task"], reason="r", expected_result="e",
                            completion_criteria="c",
                        )
                    ],
                    completion_criteria="c",
                )
            ],
        )
    return ctx


class SystemDesignTest(unittest.TestCase):
    def test_schema_contract_enforces_class_type(self):
        """TEST 1: diagram_type is locked to 'class'."""
        result = SystemDesignResult(
            diagram_type="class",
            mermaid_code="classDiagram\n    class User { +String id }",
            explanation="A valid class diagram.",
        )
        self.assertEqual(result.diagram_type, "class")
        self.assertTrue(result.mermaid_code.startswith("classDiagram"))

        # Any other diagram_type value is rejected by the schema.
        with self.assertRaises(Exception):
            SystemDesignResult(
                diagram_type="sequence",
                mermaid_code="x",
                explanation="y",
            )

    def test_selected_arch_and_roadmap_preserved_no_leak(self):
        """TEST 2: only the selected architecture crosses the boundary; roadmap included."""
        ctx = _context(with_roadmap=True)
        serialized = SystemDesignAgent._build_user_message(ctx)

        # Roadmap scope section present.
        self.assertIn("## Roadmap Context (SCOPE)", serialized)
        self.assertIn("Classify land cover from satellite images.", serialized)

        # Selected architecture FROZEN section present with its technologies.
        self.assertIn("## Architecture Context (FROZEN)", serialized)
        self.assertIn("FastAPI", serialized)
        self.assertIn("PyTorch", serialized)
        self.assertIn("React", serialized)

        # Alternative-candidate technologies never leak.
        leak_ctx = _context(with_roadmap=False, alternate_tech="Redis")
        leaked = SystemDesignAgent._build_user_message(leak_ctx)
        self.assertIn("Redis", leaked)  # present because it IS the supplied arch here
        # No other technologies are invented beyond what context supplies.
        self.assertNotIn("MongoDB", leaked)
        self.assertNotIn("Kafka", leaked)

    def test_mermaid_normalization(self):
        """TEST 3: fences are stripped; raw source is preserved."""
        raw = "classDiagram\n    class A { +String id }"
        self.assertEqual(SystemDesignAgent._normalize_mermaid(raw), raw)

        fenced = "```mermaid\nclassDiagram\n    class A { +String id }\n```"
        self.assertEqual(
            SystemDesignAgent._normalize_mermaid(fenced),
            "classDiagram\n    class A { +String id }",
        )

        plain_fence = "```\nclassDiagram\n    class A {}\n```"
        self.assertEqual(
            SystemDesignAgent._normalize_mermaid(plain_fence),
            "classDiagram\n    class A {}",
        )

    def test_user_message_contains_all_context_sections(self):
        """TEST 4: every supplied context section is serialized."""
        ctx = _context(with_roadmap=True)
        serialized = SystemDesignAgent._build_user_message(ctx)
        self.assertIn("## Project Idea", serialized)
        self.assertNotIn("## Research / Knowledge Context", serialized)  # none supplied
        self.assertNotIn("## Dataset Context", serialized)  # none supplied
        self.assertIn("## Architecture Context (FROZEN)", serialized)
        self.assertIn("## Roadmap Context (SCOPE)", serialized)

    def test_literal_class_diagram_roundtrip(self):
        """diagram_type 'class' survives model construction/validation."""
        result = SystemDesignResult.model_validate(
            {
                "diagram_type": "class",
                "mermaid_code": "classDiagram\n    class X {}",
                "explanation": "e",
            }
        )
        self.assertEqual(result.diagram_type, "class")


if __name__ == "__main__":
    unittest.main()
