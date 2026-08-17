"""Internal normalized search-result model."""

from pydantic import BaseModel


class PaperSearchResult(BaseModel):
    """Provider-agnostic normalized representation of a single search result.

    Every provider (Semantic Scholar, Crossref, etc.) maps its raw API response
    into this model before returning results to the service layer.  It is
    intentionally simpler than ``ResearchPaper`` — it holds raw metadata only,
    with no LLM-interpreted fields (summary, context, problem, etc.).
    """

    title: str
    authors: list[str]
    abstract: str | None = None
    publication_date: str | None = None  # ISO-ish: "2023", "2023-06", "2023-06-15"
    venue: str | None = None  # journal, conference, or platform
    doi: str | None = None
    url: str  # best available link
    source_provider: str  # "semantic_scholar" | "crossref"
    citation_count: int | None = None
    open_access_url: str | None = None  # direct PDF link when available
    external_ids: dict[str, str] = {}  # {"arxiv": "2106.15928", "pmid": "...", ...}
