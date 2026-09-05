"""Live execution event streaming for the LangGraph workflow (Phase 2).

This module turns LangGraph's native ``astream_events`` stream into the
product's user-safe, real-time ``StreamEvent`` vocabulary (graph/node/agent/
tool/edge/execution/...). It drives the SAME compiled graph the non-streaming
``start_workflow`` route runs — there is deliberately no second execution
path, and no duplicate run: this is the identical graph, just streamed.

It is transport-agnostic: it pushes ``StreamEvent`` objects out through an
async ``emit`` callable. The SSE route owns the wire format (queue, heartbeats,
framing). The service here owns the semantic mapping and the final-state
capture, which the route then persists with the exact same persistence helpers
the non-streaming path uses, so Phase 0/3A persistence is unchanged.

Safety: only concise, observable, action-oriented messages are emitted. Raw
LLM output, hidden reasoning and full tool payloads are never transmitted.
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Awaitable, Callable, Mapping, Sequence
from uuid import UUID

from app.agents.orchestrator.run import get_graph
from app.schemas.stream import StreamEvent
from app.services.activity import AgentActivityTracker

logger = logging.getLogger(__name__)

# Callable that accepts an event to be delivered to the client.
Emit = Callable[[StreamEvent], Awaitable[None]]

# ---------------------------------------------------------------------------
# Known workflow topology (mirrors app/agents/orchestrator/graph.py). Kept here
# as a single, explicit description of the DAG so we can derive `node.queued`
# and `edge.*` events without re-implementing or re-running any graph logic.
# ---------------------------------------------------------------------------

# node name -> human agent label (matches WorkflowRun.executed_agents labels).
AGENT_BY_NODE: dict[str, str] = {
    "knowledge_node": "knowledge",
    "dataset_node": "dataset",
    "architecture_node": "architecture",
    "roadmap_node": "roadmap",
    "system_design_node": "system_design",
}

# The five directed edges of the workflow, in topological order. START and END
# are implicit; edges only join real node pairs.
EDGES: tuple[tuple[str, str], ...] = (
    ("knowledge_node", "architecture_node"),
    ("dataset_node", "architecture_node"),
    ("architecture_node", "roadmap_node"),
    ("roadmap_node", "system_design_node"),
)

# Nodes that begin execution directly from START (parallel fan-out).
START_NODES: tuple[str, ...] = (
    "knowledge_node",
    "dataset_node",
)

# Number of upstream edges feeding each node (used to know when a node's
# required upstreams have all completed — i.e. when it becomes queued/ready).
_UPSTREAM_COUNT: dict[str, int] = {}
for _src, _dst in EDGES:
    _UPSTREAM_COUNT[_dst] = _UPSTREAM_COUNT.get(_dst, 0) + 1

# Edges keyed by their source node (for emitting edge.activated on completion).
_OUTGOING: dict[str, list[str]] = {}
for _src, _dst in EDGES:
    _OUTGOING.setdefault(_src, []).append(_dst)


def _edge_label(source: str, target: str) -> str:
    """Return a stable human/machine identifier for a directed edge."""
    return f"{source}->{target}"


# ---------------------------------------------------------------------------
# Message / progress helpers (user-safe, action-oriented).
# ---------------------------------------------------------------------------

def _provider_label(metadata: Mapping) -> str:
    """Map LangChain ``ls_provider`` metadata to a readable provider name."""
    provider = metadata.get("ls_provider") or metadata.get("llm_provider")
    if not provider:
        return "language model"
    aliases = {
        "ollama": "Ollama",
        "google-vertexai": "Google",
        "google-genai": "Google",
        "groq": "Groq",
        "openai": "OpenAI",
    }
    return aliases.get(provider, str(provider).replace("_", " ").title())


def _tool_result_summary(output) -> str | None:
    """Build a short, safe summary of a tool result (e.g. result counts)."""
    if output is None:
        return None
    text = output if isinstance(output, str) else str(output)
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict) and "results" in parsed:
            count = len(parsed["results"]) if isinstance(parsed["results"], list) else None
            if count is not None and count > 0:
                return f"found {count} results"
            return "found no results"
        if isinstance(parsed, list):
            return f"found {len(parsed)} results"
        if isinstance(parsed, dict) and "error" in parsed:
            return None
    except (ValueError, TypeError):
        pass
    return None


def _tool_result_count(output) -> int | None:
    """Parse a safe integer count from a tool result, when actually present."""
    if output is None:
        return None
    text = output if isinstance(output, str) else str(output)
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict) and isinstance(parsed.get("results"), list):
            return len(parsed["results"]) or None
        if isinstance(parsed, list):
            return len(parsed) or None
    except (ValueError, TypeError):
        pass
    return None


# ---------------------------------------------------------------------------
# LangGraph event mapper
# ---------------------------------------------------------------------------

class _NodeTracker:
    """Tracks per-node lifecycle to derive queued/completed/edge events.

    Uses the known DAG topology (``EDGES`` + upstream counts) plus observed
    node completions. It never invents a dependency: a node is only reported
    queued once ALL of its real upstream nodes have reported completed.
    """

    def __init__(self, start_nodes: Sequence[str], upstream_count: Mapping[str, int]) -> None:
        self._start = set(start_nodes)
        self._needed = dict(upstream_count)
        self._done: set[str] = set()
        self._started: set[str] = set()

    def initial_queued(self) -> list[str]:
        # Start nodes fan out from START in parallel.
        return [n for n in self._start]

    def upstreams(self, node: str) -> list[str]:
        return [src for src, dst in EDGES if dst == node]

    def rich_upstreams_done(self, node: str) -> bool:
        # START-adjacent nodes (knowledge/dataset) have no node upstreams.
        if node in self._start:
            return True
        ups = self.upstreams(node)
        return len(ups) >= self._needed.get(node, 0) and all(u in self._done for u in ups)

    def on_node_started(self, node: str) -> None:
        self._started.add(node)

    def on_node_completed(self, node: str) -> list[str]:
        """Record completion and return any downstream nodes now newly ready.

        A downstream node is ready when all of its (real) upstreams are done
        and it has not yet started. Returning them lets the stream emit a
        ``node.queued`` event the moment its dependency is satisfied.
        """
        self._done.add(node)
        newly_ready: list[str] = []
        for _src, dst in EDGES:
            if dst not in self._started and self.rich_upstreams_done(dst):
                newly_ready.append(dst)
        return newly_ready


async def stream_graph_events(
    *,
    project_id: UUID,
    workflow_run_id: UUID,
    idea: str,
    emit: Emit,
    graph=None,
) -> dict:
    """Stream one live execution of the compiled graph, returning final state.

    Emits events for graph/node/agent/tool/edge/execution namespaces and the
    ``heartbeat`` lifecycle. Returns the final ``GraphState`` dict after a
    successful run. On failure it still drains the stream (emitting terminal
    ``*failed`` events) and re-raises so the caller can finalize the run
    FAILED without persisting partial artifacts.

    ``graph`` defaults to the shared compiled workflow graph; it is injectable
    so tests can exercise the mapping against a synthetic graph.
    """
    tracker = _NodeTracker(START_NODES, _UPSTREAM_COUNT)
    graph = graph or get_graph()

    async def scope() -> dict:
        return {
            "project_id": project_id,
            "workflow_run_id": workflow_run_id,
        }

    async def yes(event_type: str, message: str, **ident) -> None:
        await emit(
            StreamEvent(
                type=event_type,
                message=message,
                **{**await scope(), **ident},
            )
        )

    async def in_node(node: str, event_type: str, message: str, **extra) -> None:
        agent = AGENT_BY_NODE.get(node)
        await emit(
            StreamEvent(
                type=event_type,
                message=message,
                **{**await scope(), "node": node, "agent": agent, **extra},
            )
        )

    # ── Curated user-facing activity layer ───────────────────────────────
    # A deterministic tracker consumes the same raw events below and emits a
    # small sequence of ``agent.activity`` events. It never alters LangGraph's
    # own events; it only adds to the outward stream.
    async def emit_activity(
        node: str, category: str, message: str, heartbeat: bool
    ) -> None:
        await in_node(
            node,
            "agent.activity",
            message,
            category=category,
            data={"heartbeat": heartbeat},
        )

    activity_tracker = AgentActivityTracker(
        emit_activity=emit_activity,
        agent_by_node=AGENT_BY_NODE,
    )

    try:
        await yes("execution.started", "Workflow execution started.")
        await yes("graph.started", "Workflow graph started.")
        for node in tracker.initial_queued():
            await in_node(node, "node.queued", f"{node} queued to run in parallel.")

        final_state: dict | None = None
        node_failed: str | None = None
        active_node: str | None = None

        try:
            async for raw in graph.astream_events({"idea": idea}, version="v2"):
                event = raw.get("event")
                metadata = raw.get("metadata") or {}
                name = raw.get("name") or ""
                data = raw.get("data") or {}
                node = metadata.get("langgraph_node")

                if event == "on_chain_start":
                    if node and node in AGENT_BY_NODE:
                        if node not in tracker._started:
                            tracker.on_node_started(node)
                            active_node = node
                            await in_node(node, "node.started", f"{node} started.")
                            await in_node(node, "agent.started", f"{AGENT_BY_NODE[node]} agent started.")
                            await activity_tracker.on_node_started(node)
                            # Emit edge.completed for the edge(s) that fed this node.
                            for src, dst in EDGES:
                                if dst == node:
                                    await yes(
                                        "edge.completed",
                                        f"Edge {_edge_label(src, dst)} traversed.",
                                        edge=_edge_label(src, dst),
                                        agent=AGENT_BY_NODE.get(src),
                                    )

                elif event == "on_chain_end" and node and node in AGENT_BY_NODE:
                    await in_node(node, "agent.completed", f"{AGENT_BY_NODE[node]} agent completed.")
                    await in_node(node, "node.completed", f"{node} completed.")
                    await activity_tracker.on_node_completed(node)
                    # Mark complete and derive newly-ready downstream nodes/edges.
                    newly_ready = tracker.on_node_completed(node)
                    for src, dst in EDGES:
                        if src == node:
                            await yes(
                                "edge.activated",
                                f"Edge {_edge_label(src, dst)} activated.",
                                edge=_edge_label(src, dst),
                                agent=AGENT_BY_NODE.get(src),
                            )
                    for nxt in newly_ready:
                        await in_node(nxt, "node.queued", f"{nxt} queued; upstream work complete.")

                elif event == "on_chain_error" and node and node in AGENT_BY_NODE:
                    node_failed = node
                    await in_node(node, "node.failed", f"{node} failed.")
                    await activity_tracker.on_node_completed(node, failed=True)

                elif event == "on_chat_model_start":
                    if not node:
                        continue
                    provider = _provider_label(metadata)
                    model = name or "model"
                    await in_node(
                        node,
                        "node.progress",
                        f"{node} is working through an LLM pass.",
                        **({"data": {"provider": provider, "model": model} if provider else {}}),
                    )
                    await in_node(
                        node,
                        "agent.progress",
                        f"{AGENT_BY_NODE.get(node, node)} agent is invoking the {provider} model ({model}).",
                        **({"data": {"provider": provider, "model": model} if provider else {}}),
                    )
                    await activity_tracker.on_llm_start(node)

                elif event == "on_chat_model_end":
                    if not node:
                        continue
                    await in_node(node, "node.progress", f"{node} finished an LLM pass.")
                    await in_node(node, "agent.progress", f"{AGENT_BY_NODE.get(node, node)} agent completed an LLM pass.")
                    output = data.get("output")
                    tool_calls = getattr(output, "tool_calls", None)
                    await activity_tracker.on_llm_end(node, has_tool_calls=bool(tool_calls))

                elif event == "on_tool_start":
                    if not node:
                        continue
                    tool_name = name or "tool"
                    args = data.get("input") or {}
                    query = args.get("query") or args.get("topic") or args.get("provider") or ""
                    extra = {}
                    if query:
                        extra["data"] = {"query": query}
                    await in_node(
                        node,
                        "tool.started",
                        f"{AGENT_BY_NODE.get(node, node)} agent calling {tool_name}."
                        + (f' Query: "{query}".' if query else ""),
                        tool=tool_name,
                        **extra,
                    )
                    await in_node(
                        node,
                        "tool.progress",
                        f"{AGENT_BY_NODE.get(node, node)} agent is querying providers via {tool_name}.",
                        tool=tool_name,
                    )
                    await activity_tracker.on_tool_start(node)

                elif event == "on_tool_end":
                    if not node:
                        continue
                    tool_name = name or "tool"
                    summary = _tool_result_summary(data.get("output"))
                    msg = f"{AGENT_BY_NODE.get(node, node)} agent tool {tool_name} completed."
                    if summary:
                        msg += f" {summary.capitalize()}."
                    await in_node(node, "tool.completed", msg, tool=tool_name)
                    await activity_tracker.on_tool_end(
                        node, count=_tool_result_count(data.get("output"))
                    )

                elif event == "on_tool_error":
                    if not node:
                        continue
                    tool_name = name or "tool"
                    await in_node(node, "tool.failed", f"Tool {tool_name} reported an error.", tool=tool_name)

                elif event == "on_chain_end" and name == "LangGraph" and "output" in data:
                    final_state = data["output"]

            if node_failed or final_state is None:
                raise RuntimeError("Workflow ended without a complete result.")

            await yes("execution.completed", "Workflow execution completed.")
            await yes("graph.completed", "Workflow graph completed.")
            return final_state

        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001 - report to client, do not kill stream
            logger.warning("Workflow stream failed: %s: %s", type(exc).__name__, exc)
            if active_node and active_node in AGENT_BY_NODE:
                await in_node(active_node, "agent.failed", f"{AGENT_BY_NODE[active_node]} agent failed.")
                await in_node(active_node, "node.failed", f"{active_node} failed.")
            await yes("execution.failed", "Workflow execution failed.", data={"error": f"{type(exc).__name__}: {exc}"})
            await yes("graph.failed", "Workflow graph failed.", data={"error": f"{type(exc).__name__}: {exc}"})
            raise

        finally:
            # Always stop the per-node heartbeat tasks — including on cancel —
            # so no activity can be emitted after the stream terminal events.
            await activity_tracker.close()

    except asyncio.CancelledError:
        raise
