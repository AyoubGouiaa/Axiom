"""Hugging Face Hub dataset provider."""

import logging
from typing import Any

from huggingface_hub import HfApi, DatasetInfo
from huggingface_hub.utils import HfHubHTTPError

from app.core.config import settings
from app.services.dataset.base import DatasetError, DatasetProvider
from app.services.dataset.models import DatasetSearchResult

logger = logging.getLogger(__name__)


def _build_result(ds: DatasetInfo) -> DatasetSearchResult:
    """Map a HuggingFace ``DatasetInfo`` to the normalised model."""
    author = ds.author or None
    name = ds.id or ""
    url = f"https://huggingface.co/datasets/{name}"

    last_modified: str | None = None
    if ds.last_modified:
        last_modified = ds.last_modified.isoformat()

    description: str | None = None
    if ds.card_data and hasattr(ds.card_data, "description"):
        description = ds.card_data.description
    elif hasattr(ds, "description") and ds.description:
        description = ds.description

    return DatasetSearchResult(
        name=name,
        author=author,
        description=description,
        tags=ds.tags or [],
        downloads=ds.downloads,
        likes=ds.likes,
        url=url,
        source_provider="huggingface",
        last_modified=last_modified,
        gated=bool(ds.gated) if ds.gated is not None else False,
        private=bool(ds.private) if ds.private is not None else False,
    )


class HuggingFaceProvider(DatasetProvider):
    """Search provider backed by the Hugging Face Hub API."""

    @property
    def name(self) -> str:
        return "huggingface"

    async def search(self, query: str, *, limit: int = 10) -> list[DatasetSearchResult]:
        token = settings.huggingface_api_key or None

        try:
            api = HfApi(token=token)
            datasets = list(
                api.list_datasets(
                    search=query,
                    limit=min(limit, 50),
                    full=False,
                )
            )
            results = [_build_result(ds) for ds in datasets if not ds.private]
        except HfHubHTTPError as exc:
            logger.debug("HuggingFace HTTP error for query=%r: %s", query, exc)
            raise DatasetError(f"HuggingFace HTTP error: {exc}") from exc
        except DatasetError:
            raise
        except Exception as exc:
            logger.debug("HuggingFace error for query=%r: %s", query, exc)
            raise DatasetError(f"HuggingFace error: {exc}") from exc

        logger.debug("HuggingFace query=%r returned %d results", query, len(results))
        return results
