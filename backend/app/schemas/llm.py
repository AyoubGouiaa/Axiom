"""Pydantic schemas for the Phase 1 LLM smoke-test endpoint."""

from pydantic import BaseModel, Field


class LLMPingRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class LLMPingResponse(BaseModel):
    model: str
    reply: str
