"""Project domain model.

One user owns many projects; every project belongs to exactly one user
(`Project.user_id` -> `users.id`). Unlike `User.id` (minted by Supabase
Auth), `Project.id` is an application-owned UUID generated on insert.

Relationship declarations are intentionally omitted: the existing models
(`User`) do not use SQLModel `Relationship`, and the association is fully
expressed by the foreign key + index on `user_id`.
"""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, text
from sqlmodel import Field, SQLModel

from app.utils.time import utcnow


class Project(SQLModel, table=True):
    __tablename__ = "projects"

    id: UUID = Field(primary_key=True, default_factory=uuid4)

    user_id: UUID = Field(foreign_key="users.id", index=True)

    title: str = Field(min_length=1, max_length=200)

    idea: str = Field(min_length=1, max_length=10000)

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
