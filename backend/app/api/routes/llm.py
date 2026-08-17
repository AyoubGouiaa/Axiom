"""LLM smoke-test endpoints (Phase 1 — AI Foundation).

A single authenticated ping verifies the whole AI foundation stack — auth,
configuration, service factory, OpenRouter client, and the chosen model —
end-to-end, before any agents or workflow exist.
"""

from fastapi import APIRouter, HTTPException, status

from app.core.config import settings
from app.core.security import CurrentUserDep
from app.schemas.llm import LLMPingRequest, LLMPingResponse
from app.services.llm import LLMError, get_llm_client

router = APIRouter(prefix="/llm", tags=["llm"])


@router.post("/ping", response_model=LLMPingResponse)
async def ping(
    payload: LLMPingRequest,
    current_user: CurrentUserDep,
) -> LLMPingResponse:
    """Send one message to the configured model and return its reply."""
    try:
        client = get_llm_client()
        reply = await client.complete(
            [{"role": "user", "content": payload.message}]
        )
    except LLMError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    return LLMPingResponse(model=settings.openrouter_model, reply=reply)
