"""Artifact domain model.

An `Artifact` is a piece of structured output the AI produced (research
papers, datasets, roadmap, architecture, diagram). It is owned directly by
a project (fast project-scoped retrieval) and records provenance via the
workflow run that generated it:

    Project 1 ---- N Artifact
    WorkflowRun 1 ---- N Artifact

`content` is JSONB: each artifact type has its own shape, and per-type
validation lives in application-layer schemas, not the database.
"""

import enum
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlmodel import Field, SQLModel

from app.utils.time import utcnow


class ArtifactType(str, enum.Enum):
    """The product's fixed taxonomy of AI-generated outputs."""

    RESEARCH_PAPERS = "RESEARCH_PAPERS"
    DATASETS = "DATASETS"
    ROADMAP = "ROADMAP"
    ARCHITECTURE = "ARCHITECTURE"
    DIAGRAM = "DIAGRAM"


class Artifact(SQLModel, table=True):
    __tablename__ = "artifacts"

    id: UUID = Field(primary_key=True, default_factory=uuid4)

    project_id: UUID = Field(foreign_key="projects.id", index=True)
    workflow_run_id: UUID = Field(foreign_key="workflow_runs.id", index=True)

    artifact_type: ArtifactType = Field(
        sa_column=sa.Column(
            sa.Enum(
                ArtifactType,
                name="artifact_type",
                values_callable=lambda members: [m.value for m in members],
            ),
            nullable=False,
        ),
    )

    produced_by_agent: str = Field(min_length=1)

    title: str = Field(min_length=1, max_length=200)

    content: dict[str, Any] = Field(
        default_factory=dict,
        sa_column=sa.Column(
            postgresql.JSONB,
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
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
