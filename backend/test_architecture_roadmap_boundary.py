"""
Roadmap isolation boundary tests.

These deterministic (no-LLM) tests prove the Architecture -> Roadmap boundary:

- TEST 1 (Architecture selection): an ArchitectureResult yields candidates and
  exactly one selected_architecture.
- TEST 2 (Roadmap isolation): RoadmapContext receives ONLY the selected
  architecture; alternative-candidate technologies never appear in the serialized
  Roadmap LLM input.
- TEST 3 (Architecture completeness): the selected architecture passed to the
  Roadmap Agent preserves overview, components, technologies, data_flow, and
  decisions.

The full end-to-end pipeline (TEST 4) is covered by test_roadmap_integration.py.
"""

import unittest

from app.agents.roadmap import RoadmapAgent, RoadmapContext
from app.schemas.architecture import (
    ArchitectureCandidate,
    ArchitectureComponent,
    ArchitectureDecision,
    ArchitectureResult,
)
from app.schemas.roadmap_detail import RoadmapPhase, RoadmapResult, RoadmapStep


def _candidate(style: str, techs: list[str]) -> ArchitectureCandidate:
    """Build a minimal but complete candidate out of per-component technologies."""
    components = [
        ArchitectureComponent(
            name="API Gateway",
            layer="Application",
            responsibility="Route and authenticate requests",
            technologies=techs,
            communicates_with=["Model Service", "Database"],
        ),
        ArchitectureComponent(
            name="Model Service",
            layer="Domain",
            responsibility="Run inference",
            technologies=["PyTorch", "ResNet50"],
            communicates_with=["API Gateway"],
        ),
    ]
    return ArchitectureCandidate(
        style=style,
        overview=f"{style} overview",
        components=components,
        data_flow=["Frontend -> API Gateway -> Model Service"],
        decisions=[
            ArchitectureDecision(
                decision=f"Use {techs[0]}",
                rationale=f"For {style}",
                tradeoffs=["complexity"],
            )
        ],
    )


class RoadmapBoundaryTest(unittest.TestCase):
    def test_architecture_selection_yields_one_selected(self):
        """TEST 1: candidates exist and exactly one is selected."""
        result = ArchitectureResult(
            candidates=[
                _candidate("layered", ["FastAPI", "PostgreSQL"]),
                _candidate("microservices", ["FastAPI", "Redis", "Kafka"]),
            ],
            selected_architecture=_candidate("layered", ["FastAPI", "PostgreSQL"]),
            selection_reason="Lowest complexity, best fit for a PFE.",
        )

        self.assertTrue(len(result.candidates) >= 2)
        self.assertTrue(result.selected_architecture is not None)
        # Exactly one selected: the model carries a single selected field, and
        # the selected architecture is one of the candidates.
        self.assertIn(result.selected_architecture.style, {c.style for c in result.candidates})

    def test_roadmap_isolation_candidate_techs_do_not_leak(self):
        """TEST 2: RoadmapContext receives only the selected architecture."""
        selected = _candidate("layered", ["FastAPI", "PostgreSQL"])
        alternate = _candidate("microservices", ["Redis", "Kafka"])

        # Build RoadmapContext from the selected architecture ONLY.
        ctx = RoadmapContext(
            idea="A satellite land-cover classifier.",
            selected_architecture=selected,
        )

        self.assertIs(ctx.selected_architecture, selected)

        serialized = RoadmapAgent._build_user_message(ctx)

        # Alternative-candidate technologies must NOT leak into roadmap input.
        for leak_tech in ["Redis", "Kafka"]:
            self.assertNotIn(
                leak_tech,
                serialized,
                f"Alternative-candidate technology {leak_tech} leaked into Roadmap input",
            )

        # Selected architecture technologies MUST be present.
        for tech in ["FastAPI", "PostgreSQL", "PyTorch", "ResNet50"]:
            self.assertIn(tech, serialized)

    def test_architecture_completeness_preserved(self):
        """TEST 3: selected architecture fields survive serialization to the LLM."""
        selected = _candidate("layered", ["FastAPI", "PostgreSQL"])

        ctx = RoadmapContext(
            idea="A satellite land-cover classifier.",
            selected_architecture=selected,
        )
        serialized = RoadmapAgent._build_user_message(ctx)

        # Style, overview, components (name/layer/responsibility), technologies,
        # data_flow, and decisions must all be present.
        self.assertIn("Style: layered", serialized)
        self.assertIn("Overview: layered overview", serialized)
        self.assertIn("API Gateway", serialized)
        self.assertIn("Application", serialized)
        self.assertIn("Run inference", serialized)
        self.assertIn("FastAPI", serialized)
        self.assertIn("Data flow:", serialized)
        self.assertIn("Frontend -> API Gateway -> Model Service", serialized)
        self.assertIn("Decisions:", serialized)
        self.assertIn("Use FastAPI", serialized)
        self.assertIn("Communicates with: Model Service, Database", serialized)

    def test_roadmap_builds_from_selected_only(self):
        """TEST 1b: RoadmapAgent serialization is driven by selected_architecture."""
        ctx = RoadmapContext(
            idea="A satellite land-cover classifier.",
            selected_architecture=_candidate("layered", ["FastAPI"]),
        )
        serialized = RoadmapAgent._build_user_message(ctx)
        # The selected architecture must be serialized (FROZEN section present).
        self.assertIn("## Architecture Context (FROZEN)", serialized)
        self.assertIn("Style: layered", serialized)

    @staticmethod
    def _phase(n, steps):
        return RoadmapPhase(
            phase_number=n, title="t", description="d", goal="g", reason="r",
            prerequisites=[],
            steps=[
                RoadmapStep(
                    step_number=1, title="s", explanation="e", tasks=["x"],
                    reason="r", expected_result="e", completion_criteria="c",
                )
                for _ in range(steps)
            ],
            completion_criteria="c",
        )

    def test_collapsed_roadmap_is_not_viable(self):
        """A single-phase roadmap is degenerate and must trigger a retry."""
        collapsed = RoadmapResult(
            project_goal="g", overview="o", phases=[self._phase(1, 1)]
        )
        empty = RoadmapResult(project_goal="g", overview="o", phases=[])
        empty_steps = RoadmapResult(
            project_goal="g", overview="o",
            phases=[self._phase(1, 0), self._phase(2, 1), self._phase(3, 1)],
        )
        viable = RoadmapResult(
            project_goal="g", overview="o",
            phases=[self._phase(i, 3) for i in range(1, 6)],
        )

        self.assertFalse(RoadmapAgent._is_viable(collapsed))
        self.assertFalse(RoadmapAgent._is_viable(empty))
        self.assertFalse(RoadmapAgent._is_viable(empty_steps))
        self.assertTrue(RoadmapAgent._is_viable(viable))

    def test_run_calls_corrective_retry_on_collapse(self):
        """run() must retry once when the first generation collapses to 1 phase."""
        from app.agents.roadmap import agent as roadmap_agent_module

        original_generate = roadmap_agent_module.RoadmapAgent._generate

        calls = {"n": 0}

        def _phase(n, steps):
            return RoadmapPhase(
                phase_number=n, title="t", description="d", goal="g", reason="r",
                prerequisites=[],
                steps=[
                    RoadmapStep(
                        step_number=1, title="s", explanation="e", tasks=["x"],
                        reason="r", expected_result="e", completion_criteria="c",
                    )
                    for _ in range(steps)
                ],
                completion_criteria="c",
            )

        async def fake_generate(self, messages):
            calls["n"] += 1
            if calls["n"] == 1:
                return RoadmapResult(
                    project_goal="g", overview="o", phases=[_phase(1, 1)]
                )
            return RoadmapResult(
                project_goal="g", overview="o",
                phases=[_phase(i, 3) for i in range(1, 5)],
            )

        roadmap_agent_module.RoadmapAgent._generate = fake_generate

        import asyncio

        try:
            ctx = RoadmapContext(idea="x")
            result = asyncio.run(roadmap_agent_module.RoadmapAgent().run(ctx))
        finally:
            roadmap_agent_module.RoadmapAgent._generate = original_generate

        self.assertEqual(calls["n"], 2)
        self.assertGreaterEqual(len(result.phases), 3)

    @staticmethod
    def _build_roadmap_with_texts(texts):
        """Build a multi-phase RoadmapResult whose phases/steps contain the given texts."""
        phases = []
        for i, text in enumerate(texts, 1):
            phases.append(
                RoadmapPhase(
                    phase_number=i,
                    title="Phase %d" % i,
                    description=text,
                    goal=text,
                    reason="r",
                    prerequisites=[],
                    steps=[
                        RoadmapStep(
                            step_number=1, title="s", explanation=text, tasks=[text],
                            reason="r", expected_result=text, completion_criteria=text,
                        )
                    ],
                    completion_criteria=text,
                )
            )
        return RoadmapResult(project_goal=texts[0], overview=texts[0], phases=phases)

    @staticmethod
    def _ctx_with_frontend(frontend_techs):
        arch = ArchitectureCandidate(
            style="layered",
            overview="o",
            components=[
                ArchitectureComponent(
                    name="Frontend", layer="frontend",
                    responsibility="UI", technologies=frontend_techs,
                    communicates_with=["Backend"],
                ),
            ],
            data_flow=["Frontend -> Backend"],
            decisions=[],
        )
        return RoadmapContext(
            idea="A land-cover classifier with 4 classes.",
            selected_architecture=arch,
        )

    def test_frontend_framework_is_consistent(self):
        """Given React in the architecture, mixed CRA+Next.js collapses to React."""
        ctx = self._ctx_with_frontend(["React"])
        from app.agents.roadmap.consistency import normalize_roadmap

        polluted = self._build_roadmap_with_texts(
            [
                "The overview mixes create-react-app and Next.js.",
                "Set up the frontend with create-react-app.",
                "Then switch scaffolding to Next.js for routing.",
                "Finish the React frontend.",
            ]
        )
        cleaned = normalize_roadmap(polluted, ctx)

        joined = [cleaned.overview, cleaned.project_goal]
        for ph in cleaned.phases:
            joined.append(ph.description)
        joined_text = " ".join(joined)
        joined_lower = joined_text.lower()
        # The mixed scaffolding collapses to React: no Next.js remains and the
        # roadmap never keeps CRA and Next.js together (both are React-family).
        self.assertNotIn("next.js", joined_lower)
        self.assertIn("react", joined_lower)
        self.assertFalse("create-react-app" in joined_lower and "next" in joined_lower)

    def test_class_count_preserved_exactly(self):
        """A 5-class claim is corrected to the idea's 4 classes."""
        from app.agents.roadmap.consistency import normalize_roadmap

        ctx = RoadmapContext(
            idea="A satellite land-cover classifier with 4 land-cover classes.",
            selected_architecture=None,
        )
        polluted = self._build_roadmap_with_texts(
            [
                "The model predicts one of 5 classes.",
                "Train the classifier to output 5 output classes.",
                "Verify the 4 land-cover classes are covered.",
            ]
        )
        cleaned = normalize_roadmap(polluted, ctx)

        joined = [cleaned.overview, cleaned.project_goal]
        for ph in cleaned.phases:
            joined.append(ph.description)
        joined_text = " ".join(joined)
        self.assertNotIn("5 class", joined_text.lower())
        self.assertIn("4 class", joined_text.lower())

    def test_postgis_removed_unless_in_architecture(self):
        """PostGIS is stripped from the roadmap when the architecture lacks it."""
        from app.agents.roadmap.consistency import normalize_roadmap

        ctx = self._ctx_with_frontend(["React"])
        polluted = self._build_roadmap_with_texts(
            [
                "Store results in PostgreSQL with PostGIS.",
                "Run geospatial queries on the data.",
                "Build the React frontend.",
            ]
        )
        cleaned = normalize_roadmap(polluted, ctx)

        joined = [cleaned.overview, cleaned.project_goal]
        for ph in cleaned.phases:
            joined.append(ph.description)
        joined_text = " ".join(joined)
        self.assertNotIn("postgis", joined_text.lower())
        self.assertNotIn("geospatial", joined_text.lower())


if __name__ == "__main__":
    unittest.main()
