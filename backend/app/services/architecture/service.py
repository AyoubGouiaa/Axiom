"""Architecture search aggregation service.

Coordinates architecture providers, deduplicates by repository full name,
and returns a combined, limited list of ``RepoSearchResult`` items.
"""

import asyncio
import logging

from .base import ArchitectureError, ArchitectureProvider
from .models import RepoSearchResult

logger = logging.getLogger(__name__)


class ArchitectureSearchService:
    """Aggregate multiple architecture providers into a single ``search()`` call."""

    def __init__(self, providers: list[ArchitectureProvider]) -> None:
        if not providers:
            raise ValueError("At least one ArchitectureProvider is required")
        self._providers = providers

    async def search(
        self, query: str, *, limit: int = 10
    ) -> list[RepoSearchResult]:
        """Fan-out to all providers, deduplicate, and return up to *limit* results.

        Raises ``ArchitectureError`` only when **every** provider fails.
        """
        provider_results: list[tuple[str, list[RepoSearchResult] | Exception]] = []

        async def _call_provider(p: ArchitectureProvider) -> None:
            try:
                res = await p.search(query, limit=limit)
                provider_results.append((p.name, res))
            except ArchitectureError as exc:
                logger.debug("Provider %s failed: %s", p.name, exc)
                provider_results.append((p.name, exc))

        await asyncio.gather(
            *[_call_provider(p) for p in self._providers],
            return_exceptions=False,
        )

        all_repos: list[RepoSearchResult] = []
        failed = 0
        for name, outcome in provider_results:
            if isinstance(outcome, Exception):
                failed += 1
            else:
                all_repos.extend(outcome)

        if failed == len(self._providers):
            raise ArchitectureError(
                "All architecture providers failed. No results available."
            )

        deduped = _deduplicate(all_repos)
        return deduped[:limit]


def _deduplicate(
    repos: list[RepoSearchResult],
) -> list[RepoSearchResult]:
    """Deduplicate by full_name (case-insensitive)."""
    seen: dict[str, RepoSearchResult] = {}
    for repo in repos:
        key = repo.full_name.lower().strip()
        existing = seen.get(key)
        if existing is None or _score(repo) > _score(existing):
            seen[key] = repo
    return list(seen.values())


def _score(repo: RepoSearchResult) -> int:
    """Heuristic: more metadata = higher score."""
    s = 0
    if repo.description:
        s += 3
    if repo.stars is not None:
        s += 2
    if repo.forks is not None:
        s += 1
    if repo.topics:
        s += 1
    return s
