"""Academic search service layer.

``get_academic_search_service()`` returns a ready-to-use ``AcademicSearchService``
pre-configured with the enabled providers.  ``PaperSearchResult`` is the
normalised model shared by all providers.
"""

from app.core.config import settings

from .base import SearchError, SearchProvider
from .models import PaperSearchResult
from .providers import CrossrefProvider, SemanticScholarProvider
from .service import AcademicSearchService

__all__ = [
    "AcademicSearchService",
    "PaperSearchResult",
    "SearchError",
    "SearchProvider",
    "get_academic_search_service",
]

_academic_search_service: AcademicSearchService | None = None


def get_academic_search_service() -> AcademicSearchService:
    """Return the process-wide academic search service.

    Builds the service lazily on first call using the configured providers.
    Semantic Scholar is always enabled. Crossref is enabled when a mailto
    address is configured (polite pool) or as a fallback with shared limits.
    """
    global _academic_search_service
    if _academic_search_service is None:
        providers: list[SearchProvider] = [
            SemanticScholarProvider(),
            CrossrefProvider(),
        ]
        _academic_search_service = AcademicSearchService(providers)
    return _academic_search_service
