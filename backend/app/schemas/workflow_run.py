"""Pydantic schemas for the workflow run entity.

A run is an execution record; the workflow engine mutates its lifecycle
fields (status, timestamps, error), not the client. `WorkflowRunCreate`
therefore carries only the owning project.
"""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.workflow_run import WorkflowRunStatus


class WorkflowRunCreate(BaseModel):
    project_id: UUID


class WorkflowRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    status: WorkflowRunStatus
    executed_agents: list[str]
    started_at: datetime | None
    completed_at: datetime | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime


class WorkflowRunUpdate(BaseModel):
    status: WorkflowRunStatus | None = None
    executed_agents: list[str] | None = Field(default=None)
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error_message: str | None = None
