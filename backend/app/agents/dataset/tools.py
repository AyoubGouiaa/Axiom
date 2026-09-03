"""Tools available to the Dataset Agent."""

import json
import logging

from langchain_core.tools import tool

from app.services.dataset import (
    DatasetSearchResult,
    DatasetSearchService,
    DatasetError,
    get_dataset_search_service,
)
from app.utils.tool_serialization import dataset_to_tool

logger = logging.getLogger(__name__)


@tool
async def search_datasets(query: str) -> str:
    """Search for public datasets on Hugging Face relevant to a query.

    Args:
        query: A natural-language search query describing the kind of dataset needed.

    Returns:
        A JSON string containing a list of matching datasets with metadata.
    """
    try:
        service: DatasetSearchService = get_dataset_search_service()
        results: list[DatasetSearchResult] = await service.search(query, limit=10)
    except DatasetError as exc:
        logger.warning("search_datasets failed for query=%r: %s", query, exc)
        return json.dumps({"error": str(exc), "results": []})

    if not results:
        return json.dumps({"results": [], "message": "No datasets found for this query."})

    serialised = [dataset_to_tool(r) for r in results]
    return json.dumps({"results": serialised}, ensure_ascii=False)
