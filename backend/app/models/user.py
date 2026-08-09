"""Application user profile model.

Backed by Supabase Auth: `id` is minted by Supabase (`auth.users.id`) and
stored here in `public.users` via a one-to-one relationship. The backend
never creates or stores credentials — only profile data.

No `server_default` on `id`: the value is always provided by Supabase Auth,
never auto-generated independently.
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, text
from sqlmodel import Field, SQLModel

from app.utils.time import utcnow


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: UUID = Field(primary_key=True)

    full_name: str = Field(min_length=1)

    created_at: datetime = Field(
        default_factory=utcnow,
        sa_type=DateTime(timezone=True),
        sa_column_kwargs={
            "server_default": text("now()"),
            "nullable": False,
        },
    )
    updated_at: datetime = Field(
        default_factory=utcnow,
        sa_type=DateTime(timezone=True),
        sa_column_kwargs={
            "server_default": text("now()"),
            "onupdate": utcnow,
            "nullable": False,
        },
    )
