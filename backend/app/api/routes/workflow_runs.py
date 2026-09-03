"""Workflow run endpoints (Phase 3B).

The frontend only requests that a workflow be started; the backend owns
execution and automatically persists the real agent outputs. No client ever
supplies ``user_id``, ``workflow_run_id``, artifact ownership, or fabricated
results — every write is derived from the authenticated user and the verified
project.

Routes (all nested under a project so ownership is enforced at the boundary):

    POST /projects/{project_id}/workflow-runs       — start & run workflow
    GET  /projects/{project_id}/workflow-runs       — list the project's runs
    GET  /projects/{project_id}/workflow-runs/{run_id}/artifacts — run's artifacts

There is deliberately NO client-facing POST/PUT/DELETE for artifacts: the
backend workflow is the sole creator of artifact rows.
"""

from __future__ import annotations

import logging
from typing import Sequence
from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from sqlmodel import select

from app.agents.orchestrator.run import run_workflow
from app.core.security import CurrentUserDep
from app.database.session import SessionDep
from app.models.artifact import Artifact, ArtifactType
from app.models.project import Project
from app.models.user import User
from app.models.workflow_run import WorkflowRun, WorkflowRunStatus
from app.schemas.artifact import ArtifactRead
from app.schemas.workflow_run import WorkflowRunRead
from app.services.persistence import (
    create_workflow_run,
    finalize_workflow_run,
    persist_artifact,
    start_workflow_run,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/projects/{project_id}/workflow-runs", tags=["workflow-runs"])

# The five graph nodes / agents, in execution order. Used to populate
# ``WorkflowRun.executed_agents`` on a successful run.
_EXECUTED_AGENTS: list[str] = [
    "knowledge",
    "dataset",
    "architecture",
    "roadmap",
    "system_design",
]

# Mapping from each LangGraph state result field to its artifact type + the
# agent that produced it. ``_persist_graph_state`` walks this to persist all
# five real results.
_STATE_FIELDS: list[tuple[str, ArtifactType, str]] = [
    ("knowledge_result", ArtifactType.RESEARCH_PAPERS, "knowledge"),
    ("dataset_result", ArtifactType.DATASETS, "dataset"),
    ("architecture_result", ArtifactType.ARCHITECTURE, "architecture"),
    ("roadmap_result", ArtifactType.ROADMAP, "roadmap"),
    ("system_design_result", ArtifactType.DIAGRAM, "system_design"),
]


def _get_owned_project_or_404(project_id: UUID, current_user: User, session) -> Project:
    """Return the authenticated user's project or raise 404.

    A project that does not exist OR does not belong to ``current_user`` yields
    the same 404, so the response never reveals another user's data.
    """
    project = session.get(Project, project_id)
    if project is None or project.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )
    return project


def _persist_graph_state(session, run: WorkflowRun, state: dict) -> None:
    """Persist the five real structured results from ``GraphState`` as artifacts.

    Each state field is a validated Pydantic result; it is handed to the
    Phase 3A persistence service (``persist_artifact``), which serializes it
    losslessly into JSONB. No database logic lives in any agent.

    All five required results are validated up front, BEFORE any row is
    written. This guarantees that a missing GraphState result cannot leave a
    partially persisted artifact set behind: the caller observes the missing
    field as a failure (run -> FAILED) with zero partial artifacts instead of
    an inconsistent partial write.
    """
    missing = [field for field, _, _ in _STATE_FIELDS if state.get(field) is None]
    if missing:
        raise RuntimeError(f"GraphState missing expected result(s): {', '.join(missing)!r}")
    for field_name, artifact_type, agent in _STATE_FIELDS:
        persist_artifact(
            session,
            run,
            artifact_type=artifact_type,
            produced_by_agent=agent,
            title=f"{artifact_type.value.replace('_', ' ').title()}",
            result=state[field_name],
        )


@router.post("", response_model=WorkflowRunRead, status_code=201)
async def start_workflow(
    project_id: UUID,
    current_user: CurrentUserDep,
    session: SessionDep,
) -> WorkflowRun:
    """Create a WorkflowRun, execute the real LangGraph workflow, and persist it.

    Lifecycle: PENDING -> RUNNING -> COMPLETED (or FAILED on error). The real
    five agent results are persisted as artifacts via the persistence service.
    Ownership is enforced on ``project_id`` before anything is created.
    """
    project = _get_owned_project_or_404(project_id, current_user, session)

    run = create_workflow_run(session, project.id)
    run = start_workflow_run(session, run)

    try:
        state = await run_workflow(project.idea)
        _persist_graph_state(session, run, state)
    except Exception as exc:  # noqa: BLE001 - must finalize FAILED for any error
        logger.exception("Workflow run %s failed", run.id)
        finalize_workflow_run(
            session,
            run,
            status=WorkflowRunStatus.FAILED,
            error_message=f"{type(exc).__name__}: {exc}",
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Workflow execution failed: {type(exc).__name__}: {exc}",
        ) from exc

    finalize_workflow_run(
        session,
        run,
        status=WorkflowRunStatus.COMPLETED,
        executed_agents=_EXECUTED_AGENTS,
    )
    return run


@router.get("", response_model=list[WorkflowRunRead])
def list_workflow_runs(
    project_id: UUID,
    current_user: CurrentUserDep,
    session: SessionDep,
) -> Sequence[WorkflowRun]:
    """Return the authenticated user's project's workflow runs, recent-first."""
    project = _get_owned_project_or_404(project_id, current_user, session)
    statement = (
        select(WorkflowRun)
        .where(WorkflowRun.project_id == project.id)
        .order_by(WorkflowRun.created_at.desc())  # type: ignore[arg-type]
    )
    return session.exec(statement).all()


def _get_owned_run_or_404(
    project_id: UUID, run_id: UUID, current_user: User, session
) -> WorkflowRun:
    """Return a workflow run belonging to the authenticated user's project.

    The run must both exist and belong to ``project``, which itself must belong
    to ``current_user`` (checked via ``_get_owned_project_or_404``). Any
    mismatch returns 404.
    """
    project = _get_owned_project_or_404(project_id, current_user, session)
    run = session.get(WorkflowRun, run_id)
    if run is None or run.project_id != project.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow run not found",
        )
    return run


@router.get("/{run_id}/artifacts", response_model=list[ArtifactRead])
def list_run_artifacts(
    project_id: UUID,
    run_id: UUID,
    current_user: CurrentUserDep,
    session: SessionDep,
) -> Sequence[Artifact]:
    """Return the artifacts belonging to one of the user's project's runs.

    Ownership is enforced first (project must belong to the user), then the run
    must belong to that project — so another user's artifacts are never exposed.
    """
    run = _get_owned_run_or_404(project_id, run_id, current_user, session)
    statement = (
        select(Artifact)
        .where(Artifact.workflow_run_id == run.id)
        .order_by(Artifact.artifact_type)
    )
    return session.exec(statement).all()
