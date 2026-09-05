"""Workflow run domain model.

A `WorkflowRun` records one execution of the complete AI workflow for a
project. For the MVP every project launches the full LangGraph workflow, so
a run maps to the entire pipeline; future messages may trigger partial
executions, but the schema already models Project 1 -> N WorkflowRun.

Artifact content is NOT stored here — only execution metadata. Actual
agent outputs belong to the future Artifact entity.
"""

import enum
from datetime import datetime
from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlmodel import Field, SQLModel

from app.utils.time import utcnow


class WorkflowRunStatus(str, enum.Enum):
    """Lifecycle of a workflow execution."""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class WorkflowRun(SQLModel, table=True):
    __tablename__ = "workflow_runs"

    id: UUID = Field(primary_key=True, default_factory=uuid4)

    project_id: UUID = Field(foreign_key="projects.id", index=True)

    status: WorkflowRunStatus = Field(
        default=WorkflowRunStatus.PENDING,
        sa_column=sa.Column(
            sa.Enum(
                WorkflowRunStatus,
                name="workflow_run_status",
                values_callable=lambda members: [m.value for m in members],
            ),
            nullable=False,
            server_default=sa.text("'PENDING'::workflow_run_status"),
        ),
    )

    executed_agents: list[str] = Field(
        default_factory=list,
        sa_column=sa.Column(
            postgresql.JSONB,
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )

    started_at: datetime | None = Field(
        default=None,
        sa_type=sa.DateTime(timezone=True),
    )
    completed_at: datetime | None = Field(
        default=None,
        sa_type=sa.DateTime(timezone=True),
    )
    error_message: str | None = Field(
        default=None,
        sa_type=sa.Text(),
    )

    created_at: datetime = Field(
        default_factory=utcnow,
        sa_type=sa.DateTime(timezone=True),
        sa_column_kwargs={
            "server_default": sa.text("now()"),
            "nullable": False,
        },
    )
    updated_at: datetime = Field(
        default_factory=utcnow,
        sa_type=sa.DateTime(timezone=True),
        sa_column_kwargs={
            "server_default": sa.text("now()"),
            "onupdate": utcnow,
            "nullable": False,
        },
    )
