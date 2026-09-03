"""Architecture Agent output contract.

Defines what the Architecture Agent is allowed/expected to return: a small set
of candidate technical architectures (grounded in the project idea, research,
and dataset context), an explicit selection of exactly ONE best candidate, and
the reason for that selection. Only the ``selected_architecture`` is passed
downstream to the Roadmap Agent.

This is the formal Pydantic contract — the LLM receives it as its response
schema and the reply is validated against it before leaving the LLM service.
"""

from pydantic import BaseModel, Field


class ArchitectureComponent(BaseModel):
    """A major architectural component."""

    name: str = Field(description="Component name")
    layer: str = Field(
        description="Layer (e.g. 'frontend', 'backend', 'database', 'infrastructure')"
    )
    responsibility: str = Field(description="What this component is responsible for")
    technologies: list[str] = Field(
        description="Technologies/frameworks used by the component"
    )
    communicates_with: list[str] = Field(
        description="Names of components it communicates with"
    )


class ArchitectureDecision(BaseModel):
    """A key architectural decision and its rationale."""

    decision: str = Field(description="The decision made")
    rationale: str | None = Field(
        default=None,
        description="Why this decision was made",
    )
    tradeoffs: list[str] = Field(
        description="Trade-offs/considerations associated with the decision"
    )


class ArchitectureCandidate(BaseModel):
    """A single candidate technical architecture."""

    style: str = Field(
        description="Architecture style/pattern (e.g. 'layered', 'microservices', 'event-driven')"
    )
    overview: str = Field(description="Short description of the proposed architecture")
    components: list[ArchitectureComponent] = Field(
        description="Major components and their responsibilities"
    )
    data_flow: list[str] = Field(
        description="Communication/data flow between components at a useful level"
    )
    decisions: list[ArchitectureDecision] = Field(
        description="Key architectural decisions with rationale and trade-offs"
    )


class ArchitectureResult(BaseModel):
    """Structured output of the Architecture Agent: candidates + one selection."""

    candidates: list[ArchitectureCandidate] = Field(
        description="The small set of distinct viable architecture candidates considered"
    )
    selected_architecture: ArchitectureCandidate = Field(
        description="Exactly ONE chosen architecture, of the best fit for the project"
    )
    selection_reason: str = Field(
        description="Concise explanation of why the selected architecture was chosen over the alternatives"
    )
