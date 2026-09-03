"""Architecture search service layer.

``get_architecture_search_service()`` returns a ready-to-use
``ArchitectureSearchService`` pre-configured with the enabled providers.
``RepoSearchResult`` is the normalised model shared by all providers.
"""

from app.core.config import settings

from .base import ArchitectureError, ArchitectureProvider
from .models import RepoSearchResult
from .providers import GitHubProvider
from .service import ArchitectureSearchService

__all__ = [
    "ArchitectureError",
    "ArchitectureProvider",
    "RepoSearchResult",
    "ArchitectureSearchService",
    "get_architecture_search_service",
]

_architecture_search_service: ArchitectureSearchService | None = None


def get_architecture_search_service() -> ArchitectureSearchService:
    """Return the process-wide architecture search service.

    Builds the service lazily on first call using the configured providers.
    """
    global _architecture_search_service
    if _architecture_search_service is None:
        providers: list[ArchitectureProvider] = [
            GitHubProvider(),
        ]
        _architecture_search_service = ArchitectureSearchService(providers)
    return _architecture_search_service
