"""Dataset Agent output contract.

Defines what the Dataset Agent is allowed/expected to return: useful datasets
related to the project. This is the formal Pydantic contract — the LLM
receives it as its response schema and the reply is validated against it
before leaving the LLM service.
"""

from pydantic import BaseModel, Field


class DatasetEntry(BaseModel):
    """A single dataset relevant to the project."""

    name: str = Field(description="Dataset name")
    provider: str = Field(description="Provider or source organization")
    url: str = Field(description="Direct URL to access the dataset")
    description: str = Field(description="What the dataset contains")
    use_case: str = Field(
        description="Purpose/use case the dataset is suited for"
    )
    domain: str = Field(description="Relevant domain (e.g. NLP, CV, finance)")
    size: str | None = Field(
        default=None,
        description="Size/scale when available (e.g. '10 GB', '1M rows')",
    )
    format: str | None = Field(
        default=None,
        description="Format/type when useful (e.g. CSV, JSON, Parquet)",
    )
    license: str | None = Field(
        default=None,
        description="License when available",
    )
    characteristics: list[str] = Field(
        description="Important characteristics of the dataset"
    )
    relevance: str = Field(
        description="Why this dataset matters for the AXIOM project"
    )
    access_info: str | None = Field(
        default=None,
        description="Useful access information (API, download, sign-up...)",
    )


class DatasetResult(BaseModel):
    """Structured output of the Dataset Agent."""

    datasets: list[DatasetEntry] = Field(
        description="Datasets related to the project"
    )
