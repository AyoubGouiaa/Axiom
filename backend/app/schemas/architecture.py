"""Architecture Agent output contract.

Defines what the Architecture Agent is allowed/expected to return: the
proposed technical architecture and technology choices for the project. This
is the formal Pydantic contract — the LLM receives it as its response schema
and the reply is validated against it before leaving the LLM service.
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


class ArchitectureResult(BaseModel):
    """Structured output of the Architecture Agent."""

    architecture_style: str = Field(
        description="Architecture style/pattern (e.g. 'layered', 'event-driven')"
    )
    overview: str = Field(description="Short description of the proposed architecture")
    components: list[ArchitectureComponent] = Field(
        description="Major components and their responsibilities"
    )
    data_flow: list[str] = Field(
        description="Communication/data flow between components at a useful level"
    )
    decisions: list[ArchitectureDecision] = Field(
        description="Important architectural decisions"
    )
