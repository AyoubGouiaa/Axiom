"""Dataset search aggregation service.

Coordinates dataset providers, deduplicates by dataset name, and returns
a combined, limited list of ``DatasetSearchResult`` items.
"""

import asyncio
import logging

from .base import DatasetError, DatasetProvider
from .models import DatasetSearchResult

logger = logging.getLogger(__name__)


class DatasetSearchService:
    """Aggregate multiple dataset providers into a single ``search()`` call."""

    def __init__(self, providers: list[DatasetProvider]) -> None:
        if not providers:
            raise ValueError("At least one DatasetProvider is required")
        self._providers = providers

    async def search(
        self, query: str, *, limit: int = 10
    ) -> list[DatasetSearchResult]:
        """Fan-out to all providers, deduplicate, and return up to *limit* results.

        Raises ``DatasetError`` only when **every** provider fails.
        """
        provider_results: list[tuple[str, list[DatasetSearchResult] | Exception]] = []

        async def _call_provider(p: DatasetProvider) -> None:
            try:
                res = await p.search(query, limit=limit)
                provider_results.append((p.name, res))
            except DatasetError as exc:
                logger.debug("Provider %s failed: %s", p.name, exc)
                provider_results.append((p.name, exc))
            except Exception as exc:
                logger.warning("Provider %s raised unexpected error: %s", p.name, exc)
                provider_results.append((p.name, DatasetError(f"{p.name}: {exc}")))

        await asyncio.gather(
            *[_call_provider(p) for p in self._providers],
            return_exceptions=False,
        )

        all_datasets: list[DatasetSearchResult] = []
        failed = 0
        for name, outcome in provider_results:
            if isinstance(outcome, Exception):
                failed += 1
            else:
                all_datasets.extend(outcome)

        if failed == len(self._providers):
            raise DatasetError(
                "All dataset providers failed. No results available."
            )

        deduped = _deduplicate(all_datasets)
        return deduped[:limit]


def _deduplicate(
    datasets: list[DatasetSearchResult],
) -> list[DatasetSearchResult]:
    """Deduplicate by dataset name (case-insensitive)."""
    seen: dict[str, DatasetSearchResult] = {}
    for ds in datasets:
        key = ds.name.lower().strip()
        existing = seen.get(key)
        if existing is None or _score(ds) > _score(existing):
            seen[key] = ds
    return list(seen.values())


def _score(ds: DatasetSearchResult) -> int:
    """Heuristic: more metadata = higher score."""
    s = 0
    if ds.description:
        s += 3
    if ds.downloads is not None:
        s += 2
    if ds.likes is not None:
        s += 1
    if ds.tags:
        s += 1
    return s
