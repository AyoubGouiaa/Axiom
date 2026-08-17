"""Abstract provider contract and shared exceptions for the search layer."""

from abc import ABC, abstractmethod

from .models import PaperSearchResult


class SearchError(Exception):
    """Raised when a search provider or the aggregation service fails."""


class SearchProvider(ABC):
    """Abstract base for academic search providers.

    Each concrete provider implements ``search()`` and exposes a ``name``
    property for logging and deduplication metadata.
    """

    @abstractmethod
    async def search(self, query: str, *, limit: int = 10) -> list[PaperSearchResult]:
        """Search for papers matching *query*.

        Returns a (possibly empty) list of normalized results.
        Raises ``SearchError`` on unrecoverable failures.
        """
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        """Short provider identifier, e.g. ``'semantic_scholar'``."""
        ...
