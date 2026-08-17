"""Dataset search service layer.

``get_dataset_search_service()`` returns a ready-to-use ``DatasetSearchService``
pre-configured with the enabled providers.  ``DatasetSearchResult`` is the
normalised model shared by all providers.
"""

from app.core.config import settings

from .base import DatasetError, DatasetProvider
from .models import DatasetSearchResult
from .providers import HuggingFaceProvider
from .service import DatasetSearchService

__all__ = [
    "DatasetError",
    "DatasetProvider",
    "DatasetSearchResult",
    "DatasetSearchService",
    "get_dataset_search_service",
]

_dataset_search_service: DatasetSearchService | None = None


def get_dataset_search_service() -> DatasetSearchService:
    """Return the process-wide dataset search service.

    Builds the service lazily on first call with the configured providers.
    """
    global _dataset_search_service
    if _dataset_search_service is None:
        providers: list[DatasetProvider] = [
            HuggingFaceProvider(),
        ]
        _dataset_search_service = DatasetSearchService(providers)
    return _dataset_search_service
