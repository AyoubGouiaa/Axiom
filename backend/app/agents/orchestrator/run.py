"""Isolated programmatic entry point for the AXIOM LangGraph workflow.

Runs the compiled LangGraph ``StateGraph`` end-to-end on a project idea and
returns the final graph state. This is a standalone entry point so the graph
can be invoked programmatically (e.g. from a script, a REPL, or a future API
route) without touching the agents, schemas, or the frontend.

Usage:
    from app.agents.orchestrator.run import run_workflow
    final_state = await run_workflow("your project idea")

Or directly from the shell (executes the workflow):
    python -m app.agents.orchestrator.run --idea "your project idea"

The model/LLM is NOT invoked here unless this module's ``__main__`` branch is
run; importing it only exposes ``run_workflow`` and the compiled graph.
"""

from __future__ import annotations

import asyncio
import sys

from app.agents.orchestrator.graph import compile_graph

_GRAPH = None


def get_graph():
    """Return a lazily-compiled singleton of the AXIOM LangGraph workflow."""
    global _GRAPH
    if _GRAPH is None:
        _GRAPH = compile_graph()
    return _GRAPH


async def run_workflow(idea: str) -> dict:
    """Invoke the compiled graph with ``idea`` and return the final state dict.

    The returned dict contains all five validated agent results
    (``knowledge_result``, ``dataset_result``, ``architecture_result``,
    ``roadmap_result``, ``system_design_result``) plus the chosen
    ``selected_architecture`` and the original ``idea``.
    """
    graph = get_graph()
    final_state = await graph.ainvoke({"idea": idea})
    return final_state


async def _main(idea: str) -> None:
    state: dict = await run_workflow(idea)
    print("=== FINAL GRAPH STATE ===")
    print("idea:", state.get("idea"))

    kr = state.get("knowledge_result")
    print("papers:", len(kr.papers) if kr else 0)

    dr = state.get("dataset_result")
    print("datasets:", len(dr.datasets) if dr else 0)

    arch = state.get("architecture_result")
    print("arch_candidates:", len(arch.candidates) if arch else 0)
    print("selected_style:", arch.selected_architecture.style if arch else None)

    rm = state.get("roadmap_result")
    print("roadmap_phases:", len(rm.phases) if rm else 0)

    sd = state.get("system_design_result")
    print("mermaid_chars:", len(sd.mermaid_code) if sd else 0)


if __name__ == "__main__":
    _idea = "A web app that helps university students find, evaluate, and match open datasets and research papers for their final-year projects."
    args = sys.argv[1:]
    if args and args[0] == "--idea" and len(args) > 1:
        _idea = args[1]
    asyncio.run(_main(_idea))
