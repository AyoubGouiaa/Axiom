"""Domain models.

Import model modules here so their tables register with SQLModel's metadata.
Alembic autogenerate reads every table through `SQLModel.metadata`, so any
model added later must be imported in this package to be detected.
"""

from app.models.artifact import Artifact, ArtifactType
from app.models.project import Project
from app.models.user import User
from app.models.workflow_run import WorkflowRun, WorkflowRunStatus

__all__ = [
    "Artifact",
    "ArtifactType",
    "Project",
    "User",
    "WorkflowRun",
    "WorkflowRunStatus",
]
