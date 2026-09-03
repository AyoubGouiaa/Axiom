"""System Design Agent output contract.

Defines what the System Design Agent is allowed/expected to return: a Mermaid
``classDiagram`` describing the software system's domain/class structure, plus
a clear explanation of the classes and relationships. The Mermaid source is
produced directly by the LLM as raw text and is meant to be rendered by the
frontend with a Mermaid renderer — the backend does not convert it to any
other format.

This is the formal Pydantic contract — the LLM receives it as its response
schema and the reply is validated against it before leaving the LLM service.
"""

from typing import Literal

from pydantic import BaseModel, Field


class SystemDesignResult(BaseModel):
    """Structured output of the System Design Agent."""

    diagram_type: Literal["class"] = Field(
        description="Type of diagram. Always 'class' for this version."
    )
    mermaid_code: str = Field(
        description=(
            "Raw Mermaid 'classDiagram' source (no Markdown fences) describing "
            "the classes, their attributes/operations, and the relationships "
            "between them, with cardinalities where reasonably supported."
        )
    )
    explanation: str = Field(
        description=(
            "Clear explanation of why each class exists, why each relationship "
            "exists, and what the cardinalities mean."
        )
    )
