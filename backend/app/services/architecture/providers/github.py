"""GitHub REST API provider."""

import logging
from typing import Any

import httpx

from app.core.config import settings
from app.services.architecture.base import ArchitectureError, ArchitectureProvider
from app.services.architecture.models import RepoSearchResult

logger = logging.getLogger(__name__)

_GITHUB_SEARCH_URL = "https://api.github.com/search/repositories"


def _build_result(item: dict[str, Any]) -> RepoSearchResult:
    """Map a single GitHub ``items`` entry to the normalised model."""
    owner_data = item.get("owner") or {}
    license_data = item.get("license") or {}

    return RepoSearchResult(
        name=item.get("name") or "",
        full_name=item.get("full_name") or "",
        url=item.get("html_url") or item.get("url") or "",
        description=item.get("description"),
        owner=owner_data.get("login"),
        language=item.get("language"),
        stars=item.get("stargazers_count"),
        forks=item.get("forks_count"),
        topics=item.get("topics") or [],
        updated_at=item.get("updated_at"),
        license=license_data.get("spdx_id"),
        source_provider="github",
    )


class GitHubProvider(ArchitectureProvider):
    """Search provider backed by the GitHub REST API."""

    @property
    def name(self) -> str:
        return "github"

    async def search(self, query: str, *, limit: int = 10) -> list[RepoSearchResult]:
        token = settings.github_api_token or None

        headers: dict[str, str] = {"Accept": "application/vnd.github+json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"

        params: dict[str, Any] = {
            "q": query,
            "per_page": min(limit, 100),
            "sort": "stars",
            "order": "desc",
        }

        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(connect=15.0, read=30.0, write=15.0, pool=15.0),
            ) as client:
                resp = await client.get(_GITHUB_SEARCH_URL, headers=headers, params=params)
                resp.raise_for_status()
        except httpx.HTTPStatusError as exc:
            logger.warning(
                "GitHub HTTP %s for query=%r: %s",
                exc.response.status_code,
                query,
                exc,
            )
            raise ArchitectureError(
                f"GitHub returned HTTP {exc.response.status_code}"
            ) from exc
        except httpx.TransportError as exc:
            logger.warning("GitHub transport error for query=%r: %s", query, exc)
            raise ArchitectureError(f"GitHub transport error: {exc}") from exc

        data: dict[str, Any] = resp.json()
        items = data.get("items") or []

        results = [_build_result(item) for item in items]
        logger.info(
            "GitHub query=%r returned %d results", query, len(results)
        )
        return results
