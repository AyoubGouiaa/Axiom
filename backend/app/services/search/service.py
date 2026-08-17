"""Academic search aggregation service.

Coordinates multiple ``SearchProvider`` instances, fans out queries
concurrently, deduplicates by DOI, and returns a combined, limited list
of ``PaperSearchResult`` items.
"""

import asyncio
import logging

from .base import SearchError, SearchProvider
from .models import PaperSearchResult

logger = logging.getLogger(__name__)


class AcademicSearchService:
    """Aggregate multiple search providers into a single ``search()`` call."""

    def __init__(self, providers: list[SearchProvider]) -> None:
        if not providers:
            raise ValueError("At least one SearchProvider is required")
        self._providers = providers

    async def search(
        self, query: str, *, limit: int = 10
    ) -> list[PaperSearchResult]:
        """Fan-out to all providers, deduplicate, and return up to *limit* results.

        Raises ``SearchError`` only when **every** provider fails.
        """
        # Fan-out: ask each provider concurrently, collect results or errors
        provider_results: list[tuple[str, list[PaperSearchResult] | Exception]] = []

        async def _call_provider(p: SearchProvider) -> None:
            try:
                res = await p.search(query, limit=limit)
                provider_results.append((p.name, res))
            except SearchError as exc:
                logger.debug("Provider %s failed: %s", p.name, exc)
                provider_results.append((p.name, exc))

        await asyncio.gather(
            *[_call_provider(p) for p in self._providers],
            return_exceptions=False,  # exceptions handled inside _call_provider
        )

        # Collect only successful result lists
        all_papers: list[PaperSearchResult] = []
        failed = 0
        for name, outcome in provider_results:
            if isinstance(outcome, Exception):
                failed += 1
            else:
                all_papers.extend(outcome)

        if failed == len(self._providers):
            raise SearchError(
                "All search providers failed. No results available."
            )

        # Deduplicate by DOI (prefer the record with more metadata)
        deduped = _deduplicate(all_papers)

        return deduped[:limit]


def _deduplicate(papers: list[PaperSearchResult]) -> list[PaperSearchResult]:
    """Deduplicate results by DOI when present.

    When the same DOI appears from multiple providers, keep the record that
    has more populated fields (title + abstract + citation_count score).
    Papers without a DOI are always kept (deduped by title exact match).
    """
    by_doi: dict[str, PaperSearchResult] = {}
    no_doi: list[PaperSearchResult] = []

    for paper in papers:
        if paper.doi:
            key = paper.doi.lower().strip()
            existing = by_doi.get(key)
            if existing is None or _metadata_score(paper) > _metadata_score(existing):
                by_doi[key] = paper
        else:
            no_doi.append(paper)

    # Also deduplicate no-DOI papers by exact title match
    seen_titles: set[str] = set()
    unique_no_doi: list[PaperSearchResult] = []
    for paper in no_doi:
        key = paper.title.lower().strip()
        if key not in seen_titles:
            seen_titles.add(key)
            unique_no_doi.append(paper)

    return list(by_doi.values()) + unique_no_doi


def _metadata_score(paper: PaperSearchResult) -> int:
    """Heuristic score: more populated fields = higher score."""
    score = 0
    if paper.abstract:
        score += 3
    if paper.citation_count is not None:
        score += 2
    if paper.open_access_url:
        score += 1
    if paper.venue:
        score += 1
    if paper.authors:
        score += 1
    return score
