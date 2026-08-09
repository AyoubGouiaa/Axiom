"""Pydantic schemas for the artifact entity.

Artifacts are produced by the workflow engine from trusted execution
context, not submitted by end users: `project_id`, `workflow_run_id` and
`produced_by_agent` are filled from the backend's own knowledge, never from
a client request.
"""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.artifact import ArtifactType


class ArtifactCreate(BaseModel):
    project_id: UUID
    workflow_run_id: UUID
    artifact_type: ArtifactType
    produced_by_agent: str = Field(min_length=1)
    title: str = Field(min_length=1, max_length=200)
    content: dict[str, Any] = Field(default_factory=dict)


class ArtifactRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    workflow_run_id: UUID
    artifact_type: ArtifactType
    produced_by_agent: str
    title: str
    content: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class ArtifactUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    content: dict[str, Any] | None = None
