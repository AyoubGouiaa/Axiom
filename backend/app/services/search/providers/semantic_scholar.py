"""Semantic Scholar Academic Graph API provider."""

import logging
from typing import Any

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.core.config import settings
from app.services.search.base import SearchError, SearchProvider
from app.services.search.models import PaperSearchResult

logger = logging.getLogger(__name__)

_S2_BASE = "https://api.semanticscholar.org/graph/v1/paper/search"
_S2_FIELDS = (
    "title,abstract,authors,year,venue,externalIds,"
    "url,citationCount,openAccessPdf,publicationDate"
)

# tenacity retry: 3 attempts, exponential wait 1s → 2s → 4s
_retry = retry(
    retry=retry_if_exception_type((httpx.HTTPStatusError, httpx.TransportError)),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=8),
    reraise=True,
)


def _build_result(item: dict[str, Any]) -> PaperSearchResult:
    """Map a single S2 paper JSON object to the normalised model."""
    authors = [
        a.get("name", "")
        for a in (item.get("authors") or [])
        if a.get("name")
    ]

    ext_ids: dict[str, str] = {}
    raw_ext = item.get("externalIds") or {}
    for key in ("DOI", "ArXiv", "PubMed", "PMID", "DBLP", "MAG", "ACL"):
        val = raw_ext.get(key)
        if val is not None:
            ext_ids[key.lower()] = str(val)

    oa_url: str | None = None
    oa_pdf = item.get("openAccessPdf")
    if isinstance(oa_pdf, dict):
        oa_url = oa_pdf.get("url")

    # Best URL: prefer S2 canonical, fall back to DOI link
    url = item.get("url") or ""
    if not url and item.get("externalIds", {}).get("DOI"):
        url = f"https://doi.org/{item['externalIds']['DOI']}"

    year = item.get("year")
    pub_date = item.get("publicationDate") or (str(year) if year else None)

    return PaperSearchResult(
        title=item.get("title") or "",
        authors=authors,
        abstract=item.get("abstract"),
        publication_date=pub_date,
        venue=item.get("venue") or None,
        doi=(item.get("externalIds") or {}).get("DOI") or None,
        url=url,
        source_provider="semantic_scholar",
        citation_count=item.get("citationCount"),
        open_access_url=oa_url,
        external_ids=ext_ids,
    )


class SemanticScholarProvider(SearchProvider):
    """Search provider backed by the Semantic Scholar Academic Graph API."""

    @property
    def name(self) -> str:
        return "semantic_scholar"

    @_retry
    async def search(self, query: str, *, limit: int = 10) -> list[PaperSearchResult]:
        headers: dict[str, str] = {}
        api_key = settings.semantic_scholar_api_key
        if api_key:
            headers["x-api-key"] = api_key

        params: dict[str, Any] = {
            "query": query,
            "fields": _S2_FIELDS,
            "limit": min(limit, 100),
        }

        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(connect=15.0, read=30.0, write=15.0, pool=15.0),
            ) as client:
                resp = await client.get(_S2_BASE, params=params, headers=headers)
                resp.raise_for_status()
        except httpx.HTTPStatusError as exc:
            logger.debug(
                "S2 HTTP %s for query=%r (expected without API key)",
                exc.response.status_code,
                query,
            )
            raise SearchError(
                f"Semantic Scholar returned HTTP {exc.response.status_code}"
            ) from exc
        except httpx.TransportError as exc:
            logger.debug("S2 transport error for query=%r: %s", query, exc)
            raise SearchError(f"Semantic Scholar transport error: {exc}") from exc

        data: dict[str, Any] = resp.json()
        raw_papers = data.get("data") or []

        results = [_build_result(p) for p in raw_papers]
        logger.debug("S2 query=%r returned %d results", query, len(results))
        return results
