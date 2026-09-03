"""Roadmap Agent output contract.

Defines what the Roadmap Agent is allowed/expected to return: a complete,
student-oriented implementation roadmap grounded in the outputs of the
Knowledge, Dataset, and Architecture agents. This is the formal Pydantic
contract — the LLM receives it as its response schema and the reply is
validated against it before leaving the LLM service.

NOTE: This is a separate schema from the scaffolded ``roadmap.py`` (Phase 2
scaffold). The Roadmap Agent uses this detailed plan structure.
"""

from pydantic import BaseModel, Field


class RoadmapStep(BaseModel):
    """A single actionable step inside a roadmap phase."""

    step_number: int = Field(description="Step number within its phase (1 = first)")
    title: str = Field(description="Short, clear title for the step")
    explanation: str = Field(
        description="What this step involves, explained in plain, student-friendly language"
    )
    tasks: list[str] = Field(
        description="Concrete, actionable subtasks the student must perform"
    )
    reason: str = Field(description="Why this step matters and why it is done now")
    expected_result: str = Field(
        description="What the student should have at the end of this step"
    )
    completion_criteria: str = Field(
        description="How the student knows this step is done and works"
    )


class RoadmapPhase(BaseModel):
    """A logical phase of the implementation roadmap."""

    phase_number: int = Field(description="Phase number in the roadmap order (1 = first)")
    title: str = Field(description="Short, clear title for the phase")
    description: str = Field(
        description="What is being built in this phase, in plain language"
    )
    goal: str = Field(description="The objective this phase achieves")
    reason: str = Field(
        description="Why this phase comes at this point and depends on the previous phase"
    )
    prerequisites: list[str] = Field(
        description="Things that must be true/completed before starting this phase"
    )
    steps: list[RoadmapStep] = Field(description="The actionable steps in this phase")
    completion_criteria: str = Field(
        description="How the student knows the whole phase is complete and works"
    )


class RoadmapResult(BaseModel):
    """Structured output of the Roadmap Agent."""

    project_goal: str = Field(
        description="A concise statement of what the finished system should do"
    )
    overview: str = Field(
        description="High-level summary of the full implementation path"
    )
    phases: list[RoadmapPhase] = Field(
        description="Phases in recommended implementation order, from setup to done"
    )
