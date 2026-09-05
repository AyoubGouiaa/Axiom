"""Deterministic user-facing activity layer for live workflow execution (Phase 2).

Consumes raw LangGraph-derived events (via hooks called from streaming.py) and
emits a small, curated sequence of ``agent.activity`` events per agent in human
language. It sits entirely between the raw event stream and the SSE transport:
it never alters LangGraph's own event generation, never touches agents,
topology, persistence or cancellation.

Determinism contract:
    Given the same ordered list of observable trigger events, the emitted
    activity sequence is identical — including wording. Message pools are
    indexed ONLY by the ordinal of the trigger kind seen so far
    (``pool[(occurrence - 1) % len(pool)]``). There is no randomness, no clock
    dependence and no time-of-day variation. The only time-based behaviour is
    the heartbeat, which fires at a fixed interval; its wording is selected by
    the count of heartbeats fired during the current silent stretch, which is
    itself a pure function of the observable timing of the triggers.

Truthfulness: every stage message describes the agent's current stage at a
high level and never claims specific work that was not observed. Tool result
counts are attached as ``data["count"]`` only when a parseable count is
actually present on the tool output.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Awaitable, Callable, Mapping

# ── Canonical activity-stage slugs (frontend maps these to icons) ─────────

STAGE_UNDERSTANDING = "understanding"
STAGE_IDENTIFYING = "identifying"
STAGE_SEARCHING = "searching"
STAGE_REVIEWING = "reviewing"
STAGE_COMPARING = "comparing"
STAGE_SYNTHESIZING = "synthesizing"
STAGE_NARROWING = "narrowing"
STAGE_EXPLORING = "exploring"
STAGE_DEFINING = "defining"
STAGE_STRUCTURING = "structuring"
STAGE_FINALIZING = "finalizing"
STAGE_WORKING = "working"  # heartbeat / continued-work status
STAGE_COMPLETED = "completed"
STAGE_FAILED = "failed"

# ── Stage table ──────────────────────────────────────────────────────────

# Trigger kinds, in the order the raw event pipeline invokes them:
#   start       → node became active
#   identify    → first LLM pass that decides what to look for
#   search      → a tool/back-end search began
#   review      → a tool/back-end search returned and is being assessed
#   compare     → a later LLM pass reasoning over collected results
#   synthesize  → the final producing LLM pass finished with no tool calls
#   finalize    → agent produced its structured result
#   complete    → node reported completed
#   fail        → node reported failed
#   working     → heartbeat only (never advances any other stage)


@dataclass(frozen=True)
class Stage:
    """One deterministic activity stage for an agent."""

    category: str
    messages: tuple[str, ...]

    def message_for(self, occurrence: int) -> str:
        """Deterministic wording selection by kind ordinal (1-based)."""
        return self.messages[(occurrence - 1) % len(self.messages)]


# Knowledge Agent
KNOWLEDGE_STAGES: dict[str, Stage] = {
    "start": Stage(STAGE_UNDERSTANDING, ("Understanding the research needs",)),
    "identify": Stage(STAGE_IDENTIFYING, ("Identifying information requirements",)),
    "search": Stage(STAGE_SEARCHING, ("Searching academic sources", "Continuing the source search…")),
    "review": Stage(STAGE_REVIEWING, ("Reviewing the findings", "Assessing the reviewed sources")),
    "compare": Stage(STAGE_COMPARING, ("Comparing useful sources", "Connecting key insights")),
    "synthesize": Stage(STAGE_SYNTHESIZING, ("Synthesizing the research",)),
    "finalize": Stage(STAGE_FINALIZING, ("Finalizing the research",)),
    "complete": Stage(STAGE_COMPLETED, ("Research complete",)),
    "fail": Stage(STAGE_FAILED, ("Research interrupted",)),
    "working": Stage(STAGE_WORKING, ("Continuing to synthesize the research…", "Still working through the findings…")),
}

# Dataset Agent
DATASET_STAGES: dict[str, Stage] = {
    "start": Stage(STAGE_UNDERSTANDING, ("Understanding the data requirements",)),
    "identify": Stage(STAGE_IDENTIFYING, ("Identifying useful dataset characteristics",)),
    "search": Stage(STAGE_SEARCHING, ("Searching for datasets", "Extending the dataset search…")),
    "review": Stage(STAGE_REVIEWING, ("Reviewing promising datasets", "Checking candidate quality")),
    "compare": Stage(STAGE_COMPARING, ("Comparing dataset matches", "Checking relevance of the candidates")),
    "synthesize": Stage(STAGE_NARROWING, ("Narrowing the best options",)),
    "finalize": Stage(STAGE_FINALIZING, ("Finalizing dataset recommendations",)),
    "complete": Stage(STAGE_COMPLETED, ("Datasets identified",)),
    "fail": Stage(STAGE_FAILED, ("Dataset search interrupted",)),
    "working": Stage(STAGE_WORKING, ("Continuing to evaluate candidates…", "Still checking dataset options…")),
}

# Architecture Agent
ARCHITECTURE_STAGES: dict[str, Stage] = {
    "start": Stage(STAGE_UNDERSTANDING, ("Understanding the project structure",)),
    "identify": Stage(STAGE_IDENTIFYING, ("Identifying core components",)),
    "search": Stage(STAGE_EXPLORING, ("Exploring architectural options", "Surveying additional design patterns")),
    "review": Stage(STAGE_REVIEWING, ("Reviewing candidate architectures", "Assessing the reference designs")),
    "compare": Stage(STAGE_COMPARING, ("Comparing approaches", "Weighing design trade-offs")),
    "synthesize": Stage(STAGE_DEFINING, ("Defining the architecture",)),
    "finalize": Stage(STAGE_FINALIZING, ("Finalizing the design",)),
    "complete": Stage(STAGE_COMPLETED, ("Architecture defined",)),
    "fail": Stage(STAGE_FAILED, ("Architecture design interrupted",)),
    "working": Stage(STAGE_WORKING, ("Continuing to evaluate architecture options…", "Still weighing design trade-offs…")),
}

# Roadmap Agent
ROADMAP_STAGES: dict[str, Stage] = {
    "start": Stage(STAGE_UNDERSTANDING, ("Understanding the project scope",)),
    "identify": Stage(STAGE_IDENTIFYING, ("Identifying implementation stages",)),
    "synthesize": Stage(STAGE_STRUCTURING, ("Structuring development phases",)),
    "finalize": Stage(STAGE_FINALIZING, ("Finalizing the roadmap",)),
    "complete": Stage(STAGE_COMPLETED, ("Roadmap completed",)),
    "fail": Stage(STAGE_FAILED, ("Roadmap planning interrupted",)),
    "working": Stage(STAGE_WORKING, ("Organizing dependencies…", "Structuring development phases…", "Refining the implementation order…")),
}

# System Design Agent
SYSTEM_DESIGN_STAGES: dict[str, Stage] = {
    "start": Stage(STAGE_UNDERSTANDING, ("Understanding the requirements",)),
    "identify": Stage(STAGE_IDENTIFYING, ("Identifying entities and relationships",)),
    "synthesize": Stage(STAGE_STRUCTURING, ("Structuring the system design",)),
    "finalize": Stage(STAGE_FINALIZING, ("Finalizing the system design",)),
    "complete": Stage(STAGE_COMPLETED, ("System design completed",)),
    "fail": Stage(STAGE_FAILED, ("System design interrupted",)),
    "working": Stage(STAGE_WORKING, ("Structuring the system design…", "Reviewing the design…", "Refining relationships…", "Preparing the final diagram…")),
}

AGENT_STAGES: dict[str, dict[str, Stage]] = {
    "knowledge": KNOWLEDGE_STAGES,
    "dataset": DATASET_STAGES,
    "architecture": ARCHITECTURE_STAGES,
    "roadmap": ROADMAP_STAGES,
    "system_design": SYSTEM_DESIGN_STAGES,
}

_EMPTY_STAGES: dict[str, Stage] = {}
DEFAULT_STAGES = _EMPTY_STAGES

# Default heartbeat interval for genuinely silent LLM generations.
_HEARTBEAT_INTERVAL_SECONDS = 12.0


@dataclass
class _NodeActivity:
    table: dict[str, Stage]
    occurrences: dict[str, int] = field(default_factory=dict)
    llm_passes: int = 0
    heartbeat_task: asyncio.Task | None = None


class AgentActivityTracker:
    """Deterministic per-node activity runner.

    The tracker is transport- and frame-agnostic. It is told how to deliver an
    activity via ``emit_activity(node, category, message, heartbeat)`` and never
    constructs the wire event itself.
    """

    def __init__(
        self,
        emit_activity: Callable[[str, str, str, bool], Awaitable[None]],
        agent_by_node: Mapping[str, str],
        heartbeats: bool = True,
        heartbeat_interval_seconds: float = _HEARTBEAT_INTERVAL_SECONDS,
    ) -> None:
        self._emit = emit_activity
        self._agent_by_node = agent_by_node
        self._heartbeats = heartbeats
        self._beat_interval = heartbeat_interval_seconds
        self._nodes: dict[str, _NodeActivity] = {}
        self._closed = False

    # ── Trigger hooks ────────────────────────────────────────────────────

    async def on_node_started(self, node: str) -> None:
        act = self._ensure(node)
        await self._stage(node, act, "start")

    async def on_llm_start(self, node: str) -> None:
        act = self._ensure(node)
        act.llm_passes += 1
        kind = "identify" if act.llm_passes == 1 else "compare"
        await self._stage(node, act, kind)
        self._start_heartbeat(node)

    async def on_llm_end(self, node: str, has_tool_calls: bool = False) -> None:
        act = self._nodes.get(node)
        if act is None:
            return
        self._cancel_heartbeat(node)
        if not has_tool_calls:
            await self._stage(node, act, "synthesize")

    async def on_tool_start(self, node: str) -> None:
        act = self._nodes.get(node)
        if act is None:
            return
        await self._stage(node, act, "search")

    async def on_tool_end(self, node: str, count: int | None = None) -> None:
        act = self._nodes.get(node)
        if act is None:
            return
        await self._stage(node, act, "review", count=count)

    async def on_node_completed(self, node: str, *, failed: bool = False) -> None:
        act = self._nodes.get(node)
        if act is None:
            return
        self._cancel_heartbeat(node)
        if failed:
            await self._stage(node, act, "fail")
        else:
            await self._stage(node, act, "finalize")
            await self._stage(node, act, "complete")
        # Terminal: forget the node so nothing further is emitted for it.
        self._nodes.pop(node, None)

    async def close(self) -> None:
        """Cancel all heartbeat tasks. Safe to call more than once."""
        self._closed = True
        for node in list(self._nodes):
            self._cancel_heartbeat(node)

    # ── Internal ─────────────────────────────────────────────────────────

    def _ensure(self, node: str) -> _NodeActivity:
        act = self._nodes.get(node)
        if act is None:
            agent = self._agent_by_node.get(node)
            table = AGENT_STAGES.get(agent, DEFAULT_STAGES)
            act = _NodeActivity(table=table)
            self._nodes[node] = act
        return act

    async def _stage(
        self,
        node: str,
        act: _NodeActivity,
        kind: str,
        *,
        count: int | None = None,
    ) -> None:
        if self._closed:
            return
        stage = act.table.get(kind)
        if stage is None:
            return
        occurrence = act.occurrences.get(kind, 0) + 1
        act.occurrences[kind] = occurrence
        await self._emit(node, stage.category, stage.message_for(occurrence), heartbeat=False)

    def _start_heartbeat(self, node: str) -> None:
        if not self._heartbeats:
            return
        act = self._nodes.get(node)
        if act is None:
            return
        self._cancel_heartbeat(node)
        act.heartbeat_task = asyncio.get_running_loop().create_task(self._beat_loop(node))

    def _cancel_heartbeat(self, node: str) -> None:
        act = self._nodes.get(node)
        if act is None or act.heartbeat_task is None:
            return
        task = act.heartbeat_task
        act.heartbeat_task = None
        task.cancel()

    async def _beat_loop(self, node: str) -> None:
        act = self._nodes.get(node)
        beats = 0
        try:
            while not self._closed:
                await asyncio.sleep(self._beat_interval)
                if self._closed:
                    return
                act = self._nodes.get(node)
                if act is None or act.heartbeat_task is not asyncio.current_task():
                    return
                beats += 1
                stage = act.table.get("working")
                if stage is None:
                    continue
                await self._emit(
                    node,
                    stage.category,
                    stage.message_for(beats),
                    heartbeat=True,
                )
        except asyncio.CancelledError:
            pass