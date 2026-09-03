"""LangGraph StateGraph orchestration for the five AXIOM agents.

This module replaces the former manual orchestration with a real LangGraph
``StateGraph``. It wires the five existing agent adapters (``nodes.py``) into
the proven workflow topology:

    START
      |--> knowledge_node ----->|
      |--> dataset_node ------->|-> architecture_node -> roadmap_node -> system_design_node -> END

``knowledge_node`` and ``dataset_node`` fan out from START (genuine LangGraph
parallelism) and converge at ``architecture_node``, which receives both results
through graph state. All downstream hand-offs happen through the shared
``GraphState`` — no growing context object is manually threaded between nodes.
"""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from app.agents.orchestrator.nodes import (
    architecture_node,
    dataset_node,
    knowledge_node,
    roadmap_node,
    system_design_node,
)
from app.agents.orchestrator.state import GraphState

# Exactly the five required node names.
NODE_NAMES: tuple[str, ...] = (
    "knowledge_node",
    "dataset_node",
    "architecture_node",
    "roadmap_node",
    "system_design_node",
)


def build_graph() -> StateGraph:
    """Construct (but do not compile) the AXIOM LangGraph workflow."""
    graph = StateGraph(GraphState)

    graph.add_node("knowledge_node", knowledge_node)
    graph.add_node("dataset_node", dataset_node)
    graph.add_node("architecture_node", architecture_node)
    graph.add_node("roadmap_node", roadmap_node)
    graph.add_node("system_design_node", system_design_node)

    # Knowledge and Dataset are genuinely parallel LangGraph branches: both
    # start from START and converge on architecture_node.
    graph.add_edge(START, "knowledge_node")
    graph.add_edge(START, "dataset_node")

    # Architecture waits for both upstream branches to complete, then Roadmap
    # waits for Architecture, and System Design waits for Roadmap.
    graph.add_edge("knowledge_node", "architecture_node")
    graph.add_edge("dataset_node", "architecture_node")
    graph.add_edge("architecture_node", "roadmap_node")
    graph.add_edge("roadmap_node", "system_design_node")
    graph.add_edge("system_design_node", END)

    return graph


def compile_graph() -> object:
    """Build and compile the AXIOM LangGraph workflow into a runnable graph."""
    return build_graph().compile()
