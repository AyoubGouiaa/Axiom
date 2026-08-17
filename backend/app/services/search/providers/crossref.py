"""Crossref REST API provider."""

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

_CROSSREF_BASE = "https://api.crossref.org/works"

_retry = retry(
    retry=retry_if_exception_type((httpx.HTTPStatusError, httpx.TransportError)),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=8),
    reraise=True,
)


def _build_result(item: dict[str, Any]) -> PaperSearchResult:
    """Map a single Crossref ``message`` item to the normalised model."""
    title_parts = item.get("title") or []
    title = title_parts[0] if title_parts else ""

    # Authors: Crossref uses ``given`` + ``family``
    authors: list[str] = []
    for author in item.get("author") or []:
        given = author.get("given", "")
        family = author.get("family", "")
        name = f"{given} {family}".strip()
        if name:
            authors.append(name)

    # Publication date — try issued → published → created
    pub_date: str | None = None
    for date_field in ("issued", "published-print", "published-online", "created"):
        dp = item.get(date_field, {}).get("date-parts", [[None]])
        if dp and dp[0] and dp[0][0]:
            parts = [str(p) for p in dp[0] if p is not None]
            pub_date = "-".join(parts) if parts else None
            if pub_date:
                break

    # DOI
    doi = item.get("DOI") or None

    # URL — prefer DOI link
    url = f"https://doi.org/{doi}" if doi else ""

    # Container title (journal/conference name)
    container = item.get("container-title") or []
    venue = container[0] if container else None

    # Abstract — Crossref sometimes has it, wrapped in JATS XML
    abstract_raw: str | None = None
    if item.get("abstract"):
        # Strip JATS XML tags if present
        import re

        abstract_raw = re.sub(r"<[^>]+>", "", item["abstract"]).strip() or None

    # Open-access URL from link[]
    oa_url: str | None = None
    for link in item.get("link") or []:
        content_type = link.get("content-type", "")
        if "pdf" in content_type or "unspecified" in content_type:
            oa_url = link.get("URL")
            break

    # Reference count (not citation count, but useful signal)
    citation_count: int | None = None
    if item.get("is-referenced-by-count"):
        citation_count = int(item["is-referenced-by-count"])

    return PaperSearchResult(
        title=title,
        authors=authors,
        abstract=abstract_raw,
        publication_date=pub_date,
        venue=venue,
        doi=doi,
        url=url,
        source_provider="crossref",
        citation_count=citation_count,
        open_access_url=oa_url,
        external_ids={"doi": doi} if doi else {},
    )


class CrossrefProvider(SearchProvider):
    """Search provider backed by the Crossref REST API."""

    @property
    def name(self) -> str:
        return "crossref"

    @_retry
    async def search(self, query: str, *, limit: int = 10) -> list[PaperSearchResult]:
        params: dict[str, Any] = {
            "query": query,
            "rows": min(limit, 100),
        }
        mailto = settings.crossref_mailto
        if mailto:
            params["mailto"] = mailto

        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(connect=15.0, read=30.0, write=15.0, pool=15.0),
            ) as client:
                resp = await client.get(_CROSSREF_BASE, params=params)
                resp.raise_for_status()
        except httpx.HTTPStatusError as exc:
            logger.warning(
                "Crossref HTTP %s for query=%r: %s",
                exc.response.status_code,
                query,
                exc,
            )
            raise SearchError(
                f"Crossref returned HTTP {exc.response.status_code}"
            ) from exc
        except httpx.TransportError as exc:
            logger.warning("Crossref transport error for query=%r: %s", query, exc)
            raise SearchError(f"Crossref transport error: {exc}") from exc

        data: dict[str, Any] = resp.json()
        items = (
            data.get("message", {}).get("items") or []
        )

        results = [_build_result(item) for item in items]
        logger.info(
            "Crossref query=%r returned %d results", query, len(results)
        )
        return results
