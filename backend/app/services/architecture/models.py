"""Internal normalised architecture-search-result model."""

from pydantic import BaseModel


class RepoSearchResult(BaseModel):
    """Provider-agnostic normalised representation of a single repository result.

    Every provider maps its raw API response into this model.  It holds raw
    metadata only, with no LLM-interpreted fields.
    """

    name: str  # e.g. "ultralytics/yolov5"
    full_name: str  # e.g. "ultralytics/yolov5"
    url: str  # best available link
    description: str | None = None
    owner: str | None = None
    language: str | None = None
    stars: int | None = None
    forks: int | None = None
    topics: list[str] = []
    updated_at: str | None = None  # ISO date string
    license: str | None = None
    source_provider: str  # "github"
