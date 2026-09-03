"""
Minimal live verification of the System Design Agent in isolation.

Uses a small, hand-constructed context (compact architecture + compact roadmap)
so the LLM call requires few tokens and fits within the running OpenRouter
credit budget, without re-running the expensive multi-agent pipeline.
"""

import asyncio
import logging
import re

from app.agents.system_design import SystemDesignAgent, SystemDesignContext
from app.schemas.architecture import (
    ArchitectureCandidate,
    ArchitectureComponent,
    ArchitectureDecision,
)
from app.schemas.roadmap_detail import RoadmapPhase, RoadmapResult, RoadmapStep

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(name)s | %(levelname)s | %(message)s")


ARCH = ArchitectureCandidate(
    style="layered",
    overview="A layered web app with a Python backend and a React frontend.",
    components=[
        ArchitectureComponent(
            name="API",
            layer="backend",
            responsibility="Serve predictions over HTTP",
            technologies=["FastAPI", "PostgreSQL"],
            communicates_with=["Frontend", "ModelService"],
        ),
        ArchitectureComponent(
            name="ModelService",
            layer="backend",
            responsibility="Run ResNet50 land-cover inference",
            technologies=["PyTorch", "ResNet50"],
            communicates_with=["API"],
        ),
        ArchitectureComponent(
            name="Frontend",
            layer="frontend",
            responsibility="User upload dashboard",
            technologies=["React"],
            communicates_with=["API"],
        ),
    ],
    data_flow=["Frontend -> API -> ModelService"],
    decisions=[ArchitectureDecision(decision="Use FastAPI", rationale="Simple PFE fit", tradeoffs=[])],
)


def _phase(n, title):
    return RoadmapPhase(
        phase_number=n, title=title, description=f"{title} description",
        goal="g", reason="r", prerequisites=[],
        steps=[
            RoadmapStep(
                step_number=1, title="Step", explanation="e", tasks=["t"],
                reason="r", expected_result="e", completion_criteria="c",
            )
        ],
        completion_criteria="c",
    )


ROADMAP = RoadmapResult(
    project_goal="Classify land cover (urban, forest, water, agriculture) from uploaded satellite images.",
    overview="Image upload -> preprocessing -> ResNet50 inference -> prediction persistence -> dashboard.",
    phases=[
        _phase(1, "Dataset prep"),
        _phase(2, "Model training"),
        _phase(3, "Backend API"),
        _phase(4, "Frontend dashboard"),
        _phase(5, "Integration"),
    ],
)


async def main():
    print("AXIOM - SYSTEM DESIGN AGENT (isolated live verification)")
    ctx = SystemDesignContext(
        idea="Users upload satellite images and receive one of four land-cover classes from a ResNet50 model, with prediction history stored in PostgreSQL and shown in a React dashboard.",
        selected_architecture=ARCH,
        roadmap_result=ROADMAP,
    )
    agent = SystemDesignAgent()
    design = await agent.run(ctx)

    print("\n" + "=" * 70)
    print("GENERATED CLASS DIAGRAM")
    print("=" * 70)
    print(f"\ndiagram_type : {design.diagram_type}")
    print("\nMERMAID CODE:\n" + "-" * 70)
    print(design.mermaid_code)
    print("-" * 70)
    print("\nEXPLANATION:\n" + "-" * 70)
    print(design.explanation)

    print("\n" + "=" * 70)
    print("VERIFICATION")
    print("=" * 70)
    assert design.diagram_type == "class", "diagram_type must be class"
    assert design.mermaid_code.strip().startswith("classDiagram"), "must start with classDiagram"
    classes = re.findall(r"(?m)^\s*class\s+(\w+)", design.mermaid_code)
    print(f"  Classes: {len(classes)} -> {classes}")
    assert len(classes) >= 3, "expected >= 3 classes"
    mermaid_lower = design.mermaid_code.lower()
    invented = ["flask", "django", "mongodb", "redis", "kafka", "kubernetes", "rabbitmq"]
    found = [t for t in invented if t in mermaid_lower]
    print(f"  Invented techs: {found or 'none'}")
    assert not found, f"introduced unsupported techs: {found}"
    print("\n✓ Valid, grounded Mermaid class diagram produced.")


if __name__ == "__main__":
    asyncio.run(main())
