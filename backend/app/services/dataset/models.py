"""Internal normalised dataset-search-result model."""

from pydantic import BaseModel


class DatasetSearchResult(BaseModel):
    """Provider-agnostic normalised representation of a single dataset result.

    Every provider maps its raw API response into this model.  It holds raw
    metadata only, with no LLM-interpreted fields.
    """

    name: str  # e.g. "ParsiAI/snappfood-sentiment-analysis"
    author: str | None = None
    description: str | None = None
    tags: list[str] = []
    downloads: int | None = None
    likes: int | None = None
    url: str  # best available link
    source_provider: str  # "huggingface"
    last_modified: str | None = None  # ISO date string
    gated: bool = False
    private: bool = False
