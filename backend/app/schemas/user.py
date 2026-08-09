"""Pydantic schemas for the user profile entity.

These describe the public API shape only. Auth is handled by Supabase, so
none of these schemas carry credentials.
"""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class UserBase(BaseModel):
    full_name: str = Field(min_length=1)


class UserCreate(UserBase):
    """Payload to create a profile.

    `id` is intentionally absent: it comes from Supabase Auth, not the client.
    """


class UserRead(UserBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    created_at: datetime
    updated_at: datetime


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1)
