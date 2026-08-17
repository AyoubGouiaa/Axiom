"""Roadmap Agent output contract.

Defines what the Roadmap Agent is allowed/expected to return: the project's
implementation path. This is the formal Pydantic contract — the LLM receives
it as its response schema and the reply is validated against it before
leaving the LLM service.
"""

import enum

from pydantic import BaseModel, Field


class Complexity(str, enum.Enum):
    """Relative difficulty of a task or phase."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class RoadmapTask(BaseModel):
    """A single implementation task."""

    name: str = Field(description="Task name")
    description: str = Field(description="What the task involves")
    dependencies: list[str] = Field(
        description="Names of tasks that must be done first"
    )
    recommended_order: int = Field(
        description="Order within its phase (1 = first)"
    )
    complexity: Complexity = Field(description="Relative difficulty")
    estimated_effort: str | None = Field(
        default=None,
        description="Estimated effort when inferable (e.g. '2-3 days')",
    )
    technologies: list[str] = Field(
        description="Technologies involved in the task"
    )
    risks: list[str] = Field(
        description="Important risks or considerations"
    )


class RoadmapPhase(BaseModel):
    """A project phase made of milestones and tasks."""

    name: str = Field(description="Phase name (e.g. 'Phase 1')")
    description: str = Field(description="Goal of the phase")
    milestones: list[str] = Field(description="Milestones that complete the phase")
    tasks: list[RoadmapTask] = Field(description="Tasks in the phase")
    complexity: Complexity = Field(description="Overall difficulty of the phase")
    estimated_effort: str | None = Field(
        default=None,
        description="Estimated effort when inferable",
    )


class RoadmapResult(BaseModel):
    """Structured output of the Roadmap Agent."""

    overview: str = Field(description="High-level summary of the implementation path")
    phases: list[RoadmapPhase] = Field(
        description="Phases in recommended implementation order"
    )
