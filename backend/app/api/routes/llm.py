"""LLM smoke-test endpoints (Phase 1 — AI Foundation).

A single authenticated ping verifies the whole AI foundation stack — auth,
configuration, the LLM model factory, and the chosen model — end-to-end,
before any agents or workflow exist.
"""

from fastapi import APIRouter, HTTPException, status

from app.core.config import settings
from app.core.security import CurrentUserDep
from app.schemas.llm import LLMPingRequest, LLMPingResponse
from app.services.llm import LLMError, get_chat_model

router = APIRouter(prefix="/llm", tags=["llm"])


@router.post("/ping", response_model=LLMPingResponse)
async def ping(
    payload: LLMPingRequest,
    current_user: CurrentUserDep,
) -> LLMPingResponse:
    """Send one message to the configured model and return its reply."""
    try:
        model = get_chat_model()
        response = await model.ainvoke(
            [{"role": "user", "content": payload.message}]
        )
        reply = response.content
        if not isinstance(reply, str):
            reply = str(reply)
    except LLMError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    return LLMPingResponse(
        model=settings.llm_model or settings.openrouter_model,
        reply=reply,
    )
