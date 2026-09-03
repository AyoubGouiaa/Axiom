"""LangGraph nodes wrapping the five existing AXIOM agents.

Each node is a thin async adapter over the corresponding, already-validated
agent. It reads the upstream results it needs from the shared ``GraphState``,
builds the agent's exact typed input context (``*Context``), calls the agent's
existing ``run()`` method, and writes the validated result back into the graph
state. No agent is modified, redesigned, or re-implemented here.
"""

from __future__ import annotations

from app.agents.architecture.agent import ArchitectureAgent
from app.agents.architecture.context import ArchitectureContext
from app.agents.dataset.agent import DatasetAgent
from app.agents.knowledge.agent import KnowledgeAgent
from app.agents.roadmap.agent import RoadmapAgent
from app.agents.roadmap.context import RoadmapContext
from app.agents.system_design.agent import SystemDesignAgent
from app.agents.system_design.context import SystemDesignContext
from app.agents.orchestrator.state import GraphState


async def knowledge_node(state: GraphState) -> dict:
    """Run the existing KnowledgeAgent on the project idea.

    The KnowledgeAgent has no upstream dependencies; it only needs ``idea``.
    Its validated ``ResearchResult`` is written to ``knowledge_result``.
    """
    agent = KnowledgeAgent()
    result = await agent.run(state["idea"])
    return {"knowledge_result": result}


async def dataset_node(state: GraphState) -> dict:
    """Run the existing DatasetAgent on the project idea.

    The DatasetAgent has no upstream dependencies; it only needs ``idea``.
    Its validated ``DatasetResult`` is written to ``dataset_result``.
    """
    agent = DatasetAgent()
    result = await agent.run(state["idea"])
    return {"dataset_result": result}


async def architecture_node(state: GraphState) -> dict:
    """Run the existing ArchitectureAgent with the Knowledge and Dataset results.

    Builds an ``ArchitectureContext`` from ``idea`` plus the two upstream
    results, calls ``ArchitectureAgent.run()``, and persists both the full
    ``ArchitectureResult`` and the extracted ``selected_architecture`` for the
    downstream Roadmap / System Design nodes.
    """
    agent = ArchitectureAgent()
    context = ArchitectureContext(
        idea=state["idea"],
        knowledge_result=state.get("knowledge_result"),
        dataset_result=state.get("dataset_result"),
    )
    result = await agent.run(context)
    return {
        "architecture_result": result,
        "selected_architecture": result.selected_architecture,
    }


async def roadmap_node(state: GraphState) -> dict:
    """Run the existing RoadmapAgent with the upstream and architecture results.

    Builds a ``RoadmapContext`` from ``idea``, the Knowledge / Dataset results,
    and the single ``selected_architecture``, then calls ``RoadmapAgent.run()``.
    """
    agent = RoadmapAgent()
    context = RoadmapContext(
        idea=state["idea"],
        knowledge_result=state.get("knowledge_result"),
        dataset_result=state.get("dataset_result"),
        selected_architecture=state.get("selected_architecture"),
    )
    result = await agent.run(context)
    return {"roadmap_result": result}


async def system_design_node(state: GraphState) -> dict:
    """Run the existing SystemDesignAgent with the full upstream context.

    Builds a ``SystemDesignContext`` from ``idea``, the Knowledge / Dataset
    results, the selected architecture, and the ``roadmap_result``, then calls
    ``SystemDesignAgent.run()``.
    """
    agent = SystemDesignAgent()
    context = SystemDesignContext(
        idea=state["idea"],
        knowledge_result=state.get("knowledge_result"),
        dataset_result=state.get("dataset_result"),
        selected_architecture=state.get("selected_architecture"),
        roadmap_result=state.get("roadmap_result"),
    )
    result = await agent.run(context)
    return {"system_design_result": result}
