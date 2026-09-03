"""LangGraph shared workflow state for the AXIOM agent pipeline.

This module defines the single typed state object that flows through the
LangGraph StateGraph. It replaces the manual construction and threading of
per-agent context objects between calls: each upstream agent writes its
validated result to the graph state, and each downstream node reads exactly
the upstream results it needs to build its own typed ``*Context`` before
invoking the corresponding existing agent.

The state intentionally mirrors the existing manual five-agent workflow:

    idea -> Knowledge || Dataset -> Architecture -> Roadmap -> System Design

and carries only what the already-validated agents require to reproduce it
under LangGraph orchestration. The Pydantic result types are the frozen schema
types returned by the existing agents (``ResearchResult``, ``DatasetResult``,
``ArchitectureResult``, ``RoadmapResult``, ``SystemDesignResult``) — they are
not redefined here.
"""

from __future__ import annotations

from typing import TypedDict

from app.schemas.architecture import ArchitectureCandidate, ArchitectureResult
from app.schemas.dataset import DatasetResult
from app.schemas.research import ResearchResult
from app.schemas.roadmap_detail import RoadmapResult
from app.schemas.system_design import SystemDesignResult


class GraphState(TypedDict, total=False):
    """Shared state threaded between the five AXIOM graph nodes.

    ``idea`` is the only required input. The remaining keys are written into
    the state by their producing node and read by downstream nodes:

    * ``knowledge_result`` — written by ``knowledge_node`` (ResearchResult).
    * ``dataset_result``   — written by ``dataset_node`` (DatasetResult).
    * ``architecture_result`` — written by ``architecture_node`` (ArchitectureResult).
    * ``selected_architecture`` — the single chosen ``ArchitectureCandidate``
      extracted from ``architecture_result``; mirrors the manual workflow where
      only ``a.selected_architecture`` crossed the downstream boundary.
    * ``roadmap_result``   — written by ``roadmap_node`` (RoadmapResult).
    * ``system_design_result`` — written by ``system_design_node`` (SystemDesignResult).

    Because the parallel upstream nodes write to disjoint keys
    (``knowledge_result`` vs ``dataset_result``), the default overwrite reducer
    is sufficient and no custom reducer is required.
    """

    idea: str
    knowledge_result: ResearchResult
    dataset_result: DatasetResult
    architecture_result: ArchitectureResult
    selected_architecture: ArchitectureCandidate
    roadmap_result: RoadmapResult
    system_design_result: SystemDesignResult
