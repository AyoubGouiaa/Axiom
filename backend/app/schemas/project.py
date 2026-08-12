"""Pydantic schemas for the project entity.

`ProjectCreate` deliberately omits `user_id`: the owning user is resolved
from the authenticated context (Supabase Auth), never trusted from the
client.
"""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ProjectCreate(BaseModel):
    idea: str = Field(min_length=1, max_length=10000)


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    title: str
    idea: str
    created_at: datetime
    updated_at: datetime


class ProjectUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
