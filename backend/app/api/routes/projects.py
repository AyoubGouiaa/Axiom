"""Project endpoints.

All endpoints are authenticated via ``CurrentUserDep`` (Supabase JWT →
``public.users`` row). The requesting user's UUID is used as ``user_id``
for every read and write — the client never supplies it.

POST /projects       — create a new project from a user idea
GET  /projects       — list the current user's projects (recent-first, capped)
GET  /projects/{id}  — fetch one of the current user's projects
"""

from typing import Sequence
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, HTTPException, status

from app.core.security import CurrentUserDep
from app.database.session import SessionDep, engine
from app.models.project import Project
from app.models.user import User
from app.schemas.project import ProjectCreate, ProjectRead
from app.services.title import generate_project_title
from sqlmodel import Session as SQLSession, select

router = APIRouter(prefix="/projects", tags=["projects"])

# Maximum characters in the auto-generated title.
# Long ideas are truncated here; LLM title generation will replace this later.
_MAX_TITLE = 80


def _title_from_idea(idea: str) -> str:
    """Derive a temporary project title from raw user input.

    Trims whitespace and clips to ``_MAX_TITLE`` characters with a trailing
    ellipsis so the sidebar stays visually usable. This is intentionally simple
    — a future LangGraph phase will generate proper titles via an LLM.
    """
    text = idea.strip()
    if len(text) <= _MAX_TITLE:
        return text
    return text[: _MAX_TITLE - 3] + "..."


@router.post("", response_model=ProjectRead, status_code=201)
async def create_project(
    payload: ProjectCreate,
    background_tasks: BackgroundTasks,
    current_user: CurrentUserDep,
    session: SessionDep,
) -> Project:
    """Create a new project owned by the authenticated user.

    The ``user_id`` is set from the verified JWT — never from the request body.
    The full idea is stored verbatim on ``Project.idea``. The sidebar title is
    set instantly from the idea text (no LLM). A background task generates a
    better LLM title (max 4 words) and patches the project row once ready.
    """
    project = Project(
        user_id=current_user.id,
        title=_title_from_idea(payload.idea),
        idea=payload.idea,
    )
    session.add(project)
    session.commit()
    session.refresh(project)

    background_tasks.add_task(_generate_and_patch_title, project.id, payload.idea)

    return project


@router.get("", response_model=list[ProjectRead])
def list_projects(
    current_user: CurrentUserDep,
    session: SessionDep,
) -> Sequence[Project]:
    """Return the authenticated user's projects, most-recent first.

    Results are capped at 20 rows — sufficient for the sidebar's Recent
    Projects list and avoids unbounded queries. A proper pagination API
    can be added later if needed.
    """
    statement = (
        select(Project)
        .where(Project.user_id == current_user.id)
        .order_by(Project.created_at.desc())  # type: ignore[arg-type]
        .limit(20)
    )
    return session.exec(statement).all()


@router.get("/{project_id}", response_model=ProjectRead)
def get_project(
    project_id: UUID,
    current_user: CurrentUserDep,
    session: SessionDep,
) -> Project:
    """Return one of the authenticated user's projects.

    Ownership is enforced server-side: a project that does not exist or does
    not belong to ``current_user`` returns 404 — the same error either way,
    so the response never reveals whether another user's project exists.
    """
    project = session.get(Project, project_id)
    if project is None or project.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )
    return project


# ---------------------------------------------------------------------------
# Background helpers
# ---------------------------------------------------------------------------

import logging

_logger = logging.getLogger(__name__)


async def _generate_and_patch_title(project_id: UUID, idea: str) -> None:
    """Generate an LLM title in the background and patch the project row.

    Uses its own DB session so it never shares the request-scoped session.
    Best-effort: failures are logged and silently ignored.
    """
    try:
        title = await generate_project_title(idea)
        if title is None:
            return  # fallback title already set, nothing to patch
        with SQLSession(engine) as s:
            project = s.get(Project, project_id)
            if project is not None:
                project.title = title
                s.add(project)
                s.commit()
    except Exception:
        _logger.exception("Background title generation failed for project %s", project_id)
