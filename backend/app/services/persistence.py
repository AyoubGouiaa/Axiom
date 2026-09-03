"""Persistence layer for the AXIOM DB foundation (Phase 3A).

Bridges the LangGraph workflow's validated, structured outputs to the
existing database schema. The four domain tables (``users``, ``projects``,
``workflow_runs``, ``artifacts``) already exist and are correct; this service
only knows how to WRITE one ``WorkflowRun`` (execution record) and READ/WRITE
``Artifact`` rows that store the five agent result types without losing their
structure.

Authentication/ownership is NOT handled here. Callers must resolve the owning
``User``/``Project`` through the existing authenticated dependency
(``app.core.security.CurrentUserDep``); every ``project_id`` written here is
backend-owned context, never a client-supplied value.

Serialization contract
-----------------------
Each agent result is a validated Pydantic ``BaseModel``. It is stored into the
existing ``artifacts.content`` JSONB column as a plain JSON dict via
``model_dump(mode=\"json\")`` and reconstructed losslessly through
``model_validate``. The ``ARTIFACT_SCHEMA_BY_TYPE`` registry is the single
mapping from ``ArtifactType`` to the frozen schema class, so any result type
can be persisted/re-read generically without per-type branching.
"""

from __future__ import annotations

from pydantic import BaseModel
from sqlmodel import Session

from app.models.artifact import Artifact, ArtifactType
from app.models.workflow_run import WorkflowRun, WorkflowRunStatus
from app.schemas.architecture import ArchitectureResult
from app.schemas.dataset import DatasetResult
from app.schemas.research import ResearchResult
from app.schemas.roadmap_detail import RoadmapResult
from app.schemas.system_design import SystemDesignResult

# ---------------------------------------------------------------------------
# Artifact type -> frozen result schema registry.
#
# This is the single source of truth mapping each product artifact taxonomy
# value to the Pydantic model it must round-trip. The Roadmap Agent emits the
# detailed plan shape (`roadmap_detail.RoadmapResult`), which is exactly the
# one registered here.
# ---------------------------------------------------------------------------
ARTIFACT_SCHEMA_BY_TYPE: dict[ArtifactType, type[BaseModel]] = {
    ArtifactType.RESEARCH_PAPERS: ResearchResult,
    ArtifactType.DATASETS: DatasetResult,
    ArtifactType.ARCHITECTURE: ArchitectureResult,
    ArtifactType.ROADMAP: RoadmapResult,
    ArtifactType.DIAGRAM: SystemDesignResult,
}


def schema_for(artifact_type: ArtifactType) -> type[BaseModel]:
    """Return the frozen result schema registered for an artifact type.

    Raises ``KeyError`` if the type is not in the registry (defensive: the
    enum is closed but a future value would otherwise fail silently on read).
    """
    return ARTIFACT_SCHEMA_BY_TYPE[artifact_type]


# ---------------------------------------------------------------------------
# Workflow run lifecycle helpers.
# ---------------------------------------------------------------------------
def create_workflow_run(session: Session, project_id) -> WorkflowRun:
    """Create a new PENDING ``WorkflowRun`` for a project and commit it.

    ``project_id`` must already be owned by the calling user (enforced by the
    authenticated call site). The run is created PENDING and marked RUNNING
    when execution actually begins via ``start_workflow_run``.
    """
    run = WorkflowRun(project_id=project_id)
    session.add(run)
    session.commit()
    session.refresh(run)
    return run


def start_workflow_run(session: Session, run: WorkflowRun) -> WorkflowRun:
    """Mark a run RUNNING, stamp ``started_at``, and commit."""
    from app.utils.time import utcnow

    run.status = WorkflowRunStatus.RUNNING
    run.started_at = utcnow()
    session.add(run)
    session.commit()
    session.refresh(run)
    return run


def finalize_workflow_run(
    session: Session,
    run: WorkflowRun,
    *,
    status: WorkflowRunStatus = WorkflowRunStatus.COMPLETED,
    executed_agents: list[str] | None = None,
    error_message: str | None = None,
) -> WorkflowRun:
    """Terminate a run: set status, stamp ``completed_at``, record agents/error.

    On ``FAILED`` the ``error_message`` is persisted for diagnostics. The run
    is committed and refreshed before being returned.
    """
    from app.utils.time import utcnow

    if executed_agents is not None:
        run.executed_agents = executed_agents
    run.status = status
    run.completed_at = utcnow()
    run.error_message = error_message
    session.add(run)
    session.commit()
    session.refresh(run)
    return run


# ---------------------------------------------------------------------------
# Artifact persist / read.
# ---------------------------------------------------------------------------
def persist_artifact(
    session: Session,
    run: WorkflowRun,
    *,
    artifact_type: ArtifactType,
    produced_by_agent: str,
    title: str,
    result: BaseModel,
) -> Artifact:
    """Persist one validated Pydantic ``result`` into a new ``Artifact`` row.

    The result is serialized losslessly (``model_dump(mode=\"json\")``) into
    the existing ``content`` JSONB column. ``project_id`` is inherited from
    ``run`` so every artifact stays within the run's project.
    """
    content = result.model_dump(mode="json")
    artifact = Artifact(
        project_id=run.project_id,
        workflow_run_id=run.id,
        artifact_type=artifact_type,
        produced_by_agent=produced_by_agent,
        title=title,
        content=content,
    )
    session.add(artifact)
    session.commit()
    session.refresh(artifact)
    return artifact


def read_artifact_content(artifact: Artifact) -> BaseModel:
    """Reconstruct the original Pydantic result from an ``Artifact`` row.

    Uses the type->schema registry so the exact frozen structured type is
    recovered, preserving the original structure (a lossless round-trip of
    ``persist_artifact``).
    """
    schema = schema_for(artifact.artifact_type)
    return schema.model_validate(artifact.content)
