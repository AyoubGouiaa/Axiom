"""Research Papers Agent output contract.

Defines what the Research Agent is allowed/expected to return: descriptions
of research papers and other sources relevant to the project. This is the
formal Pydantic contract — the LLM receives it as its response schema and the
reply is validated against it before leaving the LLM service.
"""

import enum

from pydantic import BaseModel, Field


class SourceType(str, enum.Enum):
    """Classification of where a source was published."""

    JOURNAL = "journal"
    CONFERENCE = "conference"
    PREPRINT = "preprint"
    BOOK = "book"
    DOCUMENTATION = "documentation"
    WEBSITE = "website"
    OTHER = "other"


class ResearchPaper(BaseModel):
    """A single research paper or source."""

    title: str = Field(description="Paper/source title")
    authors: list[str] = Field(description="Author names")
    publication_date: str | None = Field(
        default=None,
        description="Publication year or date, when known (e.g. '2023' or '2023-06')",
    )
    publisher: str | None = Field(
        default=None,
        description="Publisher, journal, or platform hosting the source",
    )
    url: str = Field(description="Direct URL to the source")
    source_type: SourceType = Field(description="Kind of source")
    summary: str = Field(description="Short summary of the source")
    context: str | None = Field(
        default=None,
        description="Research context/background the source is situated in",
    )
    problem: str | None = Field(
        default=None,
        description="Main problem or research question the source addresses",
    )
    findings: list[str] = Field(
        description="Important findings or contributions reported by the source"
    )
    relevance: str = Field(
        description="Why this source matters for the AXIOM project"
    )


class ResearchResult(BaseModel):
    """Structured output of the Research Papers Agent."""

    papers: list[ResearchPaper] = Field(
        description="Research papers/sources related to the project"
    )
