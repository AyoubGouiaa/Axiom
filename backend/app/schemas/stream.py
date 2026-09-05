"""Pydantic schema for live workflow execution stream events (Phase 2).

Every event a client receives over the SSE workflow stream is a serialized
``StreamEvent``. All events are user-safe: they carry observe-able, action-
oriented summaries of what the workflow is doing (which graph node, agent,
tool or edge is active and what it is producing) and NEVER expose hidden LLM
chain-of-thought, raw reasoning, or private tool payloads.

Event ``type`` values follow a dotted namespace so the frontend can group them:
``graph.*``, ``node.*``, ``agent.*``, ``tool.*``, ``edge.*``, ``execution.*``.
A lightweight ``heartbeat`` pseudo-event (plus SSE ``: ping`` comments) keeps
intermediary proxies from timing out an otherwise idle connection.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from app.utils.time import utcnow


class StreamEvent(BaseModel):
    """One user-safe event emitted during a live workflow execution."""

    # Dotted event type, e.g. ``graph.started``, ``node.completed``.
    type: str

    # Every event is pinned to exactly one project and one workflow run.
    project_id: UUID
    workflow_run_id: UUID

    # Time the event was emitted (UTC, timezone-aware; ISO-8601 serialized).
    timestamp: datetime = Field(default_factory=utcnow)

    # Concise, human-readable, user-safe description of what just happened.
    message: str

    # Identifiers (present only where applicable for the event's namespace).
    node: str | None = None
    agent: str | None = None
    tool: str | None = None
    edge: str | None = None

    # Canonical activity-stage slug, present on curated ``agent.activity``
    # events (e.g. "searching", "synthesizing", "completed"). Deterministic:
    # derived from a fixed stage machine, never free-form.
    category: str | None = None

    # Optional machine-readable payload (counts, progress fraction, provider).
    data: dict[str, Any] | None = None
