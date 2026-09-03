"""Abstract provider contract and shared exceptions for the architecture layer."""

from abc import ABC, abstractmethod

from .models import RepoSearchResult


class ArchitectureError(Exception):
    """Raised when a search provider or the aggregation service fails."""


class ArchitectureProvider(ABC):
    """Abstract base for architecture search providers."""

    @abstractmethod
    async def search(self, query: str, *, limit: int = 10) -> list[RepoSearchResult]:
        """Search for repositories matching *query*.

        Returns a (possibly empty) list of normalised results.
        Raises ``ArchitectureError`` on unrecoverable failures.
        """
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        """Short provider identifier, e.g. ``'github'``."""
        ...
