"""Compact, deterministic serialization of search results for LLM tool output.

The tool-using agents (Knowledge, Dataset, Architecture) consume these results
to make decisions and compose their final structured answers. Forwarding the
full normalized provider payload (``model_dump``) makes each tool call heavy
and buries the useful evidence. These functions emit only the fields each
agent's prompt/decision actually needs, while keeping the representation
plain, deterministic, and complete enough for the downstream research task.

The underlying provider-facing models and providers are unchanged.
"""

from app.services.architecture.models import RepoSearchResult
from app.services.dataset.models import DatasetSearchResult
from app.services.search.models import PaperSearchResult


def paper_to_tool(result: PaperSearchResult) -> dict:
    """Tool-facing view of a paper: identity, abstract, source, and links.

    Excludes low-value provider internals (``external_ids``,
    ``open_access_url``) the agent cannot act on.
    """
    return {
        "title": result.title,
        "authors": result.authors,
        "abstract": result.abstract,
        "publication_date": result.publication_date,
        "venue": result.venue,
        "doi": result.doi,
        "url": result.url,
        "source_provider": result.source_provider,
        "citation_count": result.citation_count,
    }


def dataset_to_tool(result: DatasetSearchResult) -> dict:
    """Tool-facing view of a dataset: identity, description, and access info.

    ``gated``/``private`` are kept because they are the access information the
    agent must report honestly. Excludes churn-y raw metadata the agent cannot
    reason about (``last_modified``, ``source_provider``).
    """
    return {
        "name": result.name,
        "author": result.author,
        "description": result.description,
        "tags": result.tags,
        "downloads": result.downloads,
        "likes": result.likes,
        "url": result.url,
        "gated": result.gated,
        "private": result.private,
    }


def repo_to_tool(result: RepoSearchResult) -> dict:
    """Tool-facing view of a GitHub repo: identity, quality signals, topics.

    Excludes fields redundant with the rest (``full_name``) or irrelevant to
    the agent's decision (``updated_at``, ``source_provider``).
    """
    return {
        "name": result.name,
        "url": result.url,
        "description": result.description,
        "owner": result.owner,
        "language": result.language,
        "stars": result.stars,
        "forks": result.forks,
        "topics": result.topics,
        "license": result.license,
    }