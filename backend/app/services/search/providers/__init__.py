"""Academic search provider implementations."""

from .crossref import CrossrefProvider
from .semantic_scholar import SemanticScholarProvider

__all__ = ["CrossrefProvider", "SemanticScholarProvider"]
