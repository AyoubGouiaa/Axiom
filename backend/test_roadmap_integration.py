"""
AXIOM — Roadmap Agent Integration Test.

Runs the complete pipeline:

    Knowledge → Dataset → Architecture → Roadmap

and verifies that a non-empty, coherent roadmap is produced.
"""

import asyncio
import logging

from app.agents.knowledge import KnowledgeAgent
from app.agents.dataset import DatasetAgent
from app.agents.architecture import ArchitectureAgent, ArchitectureContext
from app.agents.roadmap import RoadmapAgent, RoadmapContext

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger("AXIOM-ROADMAP-INTEGRATION")


PROJECT_IDEA = """
Build an AI-powered system that analyzes satellite images to detect and
classify different types of land cover (urban, forest, water, agriculture).
Users upload satellite images through a web interface and receive predictions
from a trained deep learning model. The project includes data preprocessing,
model training, inference, an API backend, a database for prediction history,
and a simple frontend dashboard.
"""


async def main():
    print("=" * 80)
    print("AXIOM - ROADMAP AGENT INTEGRATION")
    print("KNOWLEDGE > DATASET > ARCHITECTURE > ROADMAP")
    print("=" * 80)

    print("\nPROJECT IDEA")
    print("-" * 80)
    print(PROJECT_IDEA)

    # 1. Knowledge Agent
    print("\n\n# [1/4] KNOWLEDGE AGENT")
    knowledge_agent = KnowledgeAgent()
    knowledge_result = await knowledge_agent.run(PROJECT_IDEA)
    print(f"✓ Knowledge Agent finished: {len(knowledge_result.papers)} papers")
    for p in knowledge_result.papers:
        print(f"    - {p.title} [relevance={p.relevance}]")

    # 2. Dataset Agent
    print("\n\n# [2/4] DATASET AGENT")
    dataset_agent = DatasetAgent()
    dataset_result = await dataset_agent.run(PROJECT_IDEA)
    print(f"✓ Dataset Agent finished: {len(dataset_result.datasets)} datasets")
    for ds in dataset_result.datasets:
        print(f"    - {ds.name} [{ds.domain}]")

    # 3. Architecture Agent
    print("\n\n# [3/4] ARCHITECTURE AGENT")
    architecture_context = ArchitectureContext(
        idea=PROJECT_IDEA,
        knowledge_result=knowledge_result,
        dataset_result=dataset_result,
    )
    architecture_agent = ArchitectureAgent()
    architecture_result = await architecture_agent.run(architecture_context)
    print(f"✓ Architecture Agent finished: {len(architecture_result.candidates)} candidates")
    print(f"    Selected: {architecture_result.selected_architecture.style}")
    print(f"    Reason  : {architecture_result.selection_reason}")
    print(
        f"    Selected components: {len(architecture_result.selected_architecture.components)}"
    )

    # 4. Roadmap Agent — receives ONLY the selected architecture
    print("\n\n# [4/4] ROADMAP AGENT")
    roadmap_context = RoadmapContext(
        idea=PROJECT_IDEA,
        knowledge_result=knowledge_result,
        dataset_result=dataset_result,
        selected_architecture=architecture_result.selected_architecture,
    )
    roadmap_agent = RoadmapAgent()
    roadmap = await roadmap_agent.run(roadmap_context)

    # Print the roadmap
    print("\n" + "=" * 80)
    print("GENERATED ROADMAP")
    print("=" * 80)

    print(f"\nProject goal:\n{roadmap.project_goal}")
    print(f"\nOverview:\n{roadmap.overview}")

    for phase in roadmap.phases:
        print(f"\n{'=' * 60}")
        print(f"PHASE {phase.phase_number}: {phase.title}")
        print(f"{'=' * 60}")
        print(f"Description: {phase.description}")
        print(f"Goal: {phase.goal}")
        print(f"Reason: {phase.reason}")
        print(f"Prerequisites: {phase.prerequisites}")
        for step in phase.steps:
            print(f"\n  Step {step.step_number}: {step.title}")
            print(f"    Explanation: {step.explanation}")
            print(f"    Tasks:")
            for task in step.tasks:
                print(f"      - {task}")
            print(f"    Reason: {step.reason}")
            print(f"    Expected result: {step.expected_result}")
            print(f"    Completion criteria: {step.completion_criteria}")
        print(f"\n  Phase completion criteria: {phase.completion_criteria}")

    # Verification
    print("\n" + "=" * 80)
    print("VERIFICATION")
    print("=" * 80)
    total_steps = sum(len(phase.steps) for phase in roadmap.phases)
    print(f"  Phases : {len(roadmap.phases)}")
    print(f"  Steps  : {total_steps}")

    assert len(roadmap.phases) > 0, "Roadmap produced no phases!"
    assert all(len(p.steps) > 0 for p in roadmap.phases), "A phase has no steps!"
    print("\n✓ Non-empty roadmap produced (non-trivial phases + steps).")


if __name__ == "__main__":
    asyncio.run(main())
