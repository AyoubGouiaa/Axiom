"""Tools available to the Architecture Agent."""

import json
import logging

from langchain_core.tools import tool

from app.services.architecture import (
    ArchitectureSearchService,
    ArchitectureError,
    RepoSearchResult,
    get_architecture_search_service,
)
from app.utils.tool_serialization import repo_to_tool

logger = logging.getLogger(__name__)


@tool
async def search_architecture(query: str) -> str:
    """Search GitHub for public repositories relevant to a technical architecture query.

    Args:
        query: A focused search query describing the technology, framework, or
            technical domain to research.

    Returns:
        A JSON string containing a list of matching repositories with metadata.
    """
    try:
        service: ArchitectureSearchService = get_architecture_search_service()
        results: list[RepoSearchResult] = await service.search(query, limit=10)
    except ArchitectureError as exc:
        logger.warning("search_architecture failed for query=%r: %s", query, exc)
        return json.dumps({"error": str(exc), "results": []})

    if not results:
        return json.dumps({"results": [], "message": "No repositories found for this query."})

    serialised = [repo_to_tool(r) for r in results]
    return json.dumps({"results": serialised}, ensure_ascii=False)
