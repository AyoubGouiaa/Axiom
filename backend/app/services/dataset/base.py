"""Abstract provider contract and shared exceptions for the dataset layer."""

from abc import ABC, abstractmethod

from .models import DatasetSearchResult


class DatasetError(Exception):
    """Raised when a dataset provider or the aggregation service fails."""


class DatasetProvider(ABC):
    """Abstract base for dataset search providers."""

    @abstractmethod
    async def search(self, query: str, *, limit: int = 10) -> list[DatasetSearchResult]:
        """Search for datasets matching *query*.

        Returns a (possibly empty) list of normalised results.
        Raises ``DatasetError`` on unrecoverable failures.
        """
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        """Short provider identifier, e.g. ``'huggingface'``."""
        ...
