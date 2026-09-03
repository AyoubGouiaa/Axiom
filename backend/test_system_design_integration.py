"""
AXIOM — System Design Agent Integration Test.

Runs the complete pipeline:

    Knowledge → Dataset → Architecture → Roadmap → System Design

and verifies that a non-empty, coherent Mermaid class diagram is produced and
that it is grounded in the selected architecture (no invented technologies).
"""

import asyncio
import logging
import re

from app.agents.knowledge import KnowledgeAgent
from app.agents.dataset import DatasetAgent
from app.agents.architecture import ArchitectureAgent, ArchitectureContext
from app.agents.roadmap import RoadmapAgent, RoadmapContext
from app.agents.system_design import SystemDesignAgent, SystemDesignContext

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger("AXIOM-SYSTEM-DESIGN-INTEGRATION")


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
    print("AXIOM - SYSTEM DESIGN AGENT INTEGRATION")
    print("KNOWLEDGE > DATASET > ARCHITECTURE > ROADMAP > SYSTEM DESIGN")
    print("=" * 80)

    # 1. Knowledge
    print("\n# [1/5] KNOWLEDGE AGENT")
    knowledge_agent = KnowledgeAgent()
    knowledge_result = await knowledge_agent.run(PROJECT_IDEA)
    print(f"✓ {len(knowledge_result.papers)} papers")

    # 2. Dataset
    print("\n# [2/5] DATASET AGENT")
    dataset_agent = DatasetAgent()
    dataset_result = await dataset_agent.run(PROJECT_IDEA)
    print(f"✓ {len(dataset_result.datasets)} datasets")

    # 3. Architecture
    print("\n# [3/5] ARCHITECTURE AGENT")
    architecture_context = ArchitectureContext(
        idea=PROJECT_IDEA,
        knowledge_result=knowledge_result,
        dataset_result=dataset_result,
    )
    architecture_agent = ArchitectureAgent()
    architecture_result = await architecture_agent.run(architecture_context)
    selected = architecture_result.selected_architecture
    print(f"✓ Selected: {selected.style} ({len(selected.components)} components)")

    # 4. Roadmap
    print("\n# [4/5] ROADMAP AGENT")
    roadmap_context = RoadmapContext(
        idea=PROJECT_IDEA,
        knowledge_result=knowledge_result,
        dataset_result=dataset_result,
        selected_architecture=selected,
    )
    roadmap_agent = RoadmapAgent()
    roadmap = await roadmap_agent.run(roadmap_context)
    print(f"✓ Roadmap: {len(roadmap.phases)} phases")

    # 5. System Design
    print("\n# [5/5] SYSTEM DESIGN AGENT")
    system_design_context = SystemDesignContext(
        idea=PROJECT_IDEA,
        knowledge_result=knowledge_result,
        dataset_result=dataset_result,
        selected_architecture=selected,
        roadmap_result=roadmap,
    )
    system_design_agent = SystemDesignAgent()
    design = await system_design_agent.run(system_design_context)

    print("\n" + "=" * 80)
    print("GENERATED CLASS DIAGRAM")
    print("=" * 80)
    print(f"\ndiagram_type : {design.diagram_type}")
    print("\nMERMAID CODE:")
    print("-" * 80)
    print(design.mermaid_code)
    print("-" * 80)
    print("\nEXPLANATION:")
    print(design.explanation)

    # --- Verification ---
    print("\n" + "=" * 80)
    print("VERIFICATION")
    print("=" * 80)

    assert design.diagram_type == "class", "diagram_type must be 'class'"
    assert design.mermaid_code.strip().startswith("classDiagram"), "Mermaid must start with classDiagram"
    assert "\n    class " in design.mermaid_code, "Mermaid must contain at least one class"
    assert design.explanation.strip(), "Explanation must be non-empty"

    class_names = re.findall(r"(?m)^\s*class\s+(\w+)", design.mermaid_code)
    print(f"  Classes in diagram: {len(class_names)} -> {class_names}")
    assert len(class_names) >= 3, "Expected at least 3 classes for medium complexity"

    # Grounding: technologies mentioned must come from the selected architecture.
    arch_techs = {t.lower() for c in selected.components for t in c.technologies}
    invented = ["flask", "django", "mongodb", "redis", "kafka",
                "kubernetes", "rabbitmq", "aws", "s3"]
    mermaid_lower = design.mermaid_code.lower()
    found_invented = [t for t in invented if t in mermaid_lower]
    print(f"  Invented technologies present: {found_invented or 'none'}")
    assert not found_invented, f"Roadmap/diagram introduced unsupported technologies: {found_invented}"

    print("\n✓ Valid, grounded Mermaid class diagram produced.")


if __name__ == "__main__":
    asyncio.run(main())
