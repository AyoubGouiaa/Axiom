"""Tools available to the Knowledge / Research Papers Agent."""

import json
import logging

from langchain_core.tools import tool

from app.services.search import (
    AcademicSearchService,
    PaperSearchResult,
    SearchError,
    get_academic_search_service,
)
from app.utils.tool_serialization import paper_to_tool

logger = logging.getLogger(__name__)


@tool
async def search_papers(query: str) -> str:
    """Search for research papers and authoritative technical sources relevant to a query.

    Args:
        query: A natural-language search query describing the topic.

    Returns:
        A JSON string containing a list of matching papers with metadata.
    """
    try:
        service: AcademicSearchService = get_academic_search_service()
        results: list[PaperSearchResult] = await service.search(query, limit=8)
    except SearchError as exc:
        logger.warning("search_papers failed for query=%r: %s", query, exc)
        return json.dumps({"error": str(exc), "results": []})

    if not results:
        return json.dumps({"results": [], "message": "No results found for this query."})

    serialised = [paper_to_tool(r) for r in results]
    return json.dumps({"results": serialised}, ensure_ascii=False)