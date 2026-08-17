"""Diagram Agent output contract.

Defines what the Diagram Agent is allowed/expected to return: structured
information describing the project's architecture/system diagram — not an
image. This is the formal Pydantic contract; a future phase will render the
actual diagram (e.g. Mermaid) from this structured description.
"""

import enum

from pydantic import BaseModel, Field


class DiagramType(str, enum.Enum):
    """Kind of diagram being described."""

    ARCHITECTURE = "architecture"
    COMPONENT = "component"
    CLASS = "class"
    SEQUENCE = "sequence"
    FLOWCHART = "flowchart"
    ER = "entity_relationship"


class RelationshipType(str, enum.Enum):
    """Kind of relationship between two components."""

    DEPENDENCY = "dependency"
    ASSOCIATION = "association"
    COMPOSITION = "composition"
    INHERITANCE = "inheritance"
    DATA_FLOW = "data_flow"
    CALLS = "calls"


class DiagramComponent(BaseModel):
    """A component/entity/actor in the diagram."""

    id: str = Field(description="Stable identifier referenced by relationships")
    name: str = Field(description="Display name of the component")
    kind: str = Field(
        description="Kind of element (e.g. 'service', 'database', 'client', 'actor')"
    )
    attributes: list[str] = Field(
        default_factory=list,
        description="Important attributes/responsibilities of the component",
    )
    description: str | None = Field(
        default=None,
        description="Short description of the component's role",
    )


class DiagramRelationship(BaseModel):
    """A relationship between two diagram components."""

    source: str = Field(description="id of the source component")
    target: str = Field(description="id of the target component")
    type: RelationshipType = Field(description="Kind of relationship")
    label: str | None = Field(
        default=None,
        description="Optional label for the relationship edge",
    )


class DiagramResult(BaseModel):
    """Structured output of the Diagram Agent."""

    diagram_type: DiagramType = Field(description="Type of diagram")
    purpose: str = Field(description="What the diagram is meant to convey")
    components: list[DiagramComponent] = Field(
        description="Components/entities/actors in the diagram"
    )
    relationships: list[DiagramRelationship] = Field(
        description="Relationships between components"
    )
