"""Project endpoints.

All endpoints are authenticated via ``CurrentUserDep`` (Supabase JWT →
``public.users`` row). The requesting user's UUID is used as ``user_id``
for every read and write — the client never supplies it.

POST /projects  — create a new project from a user idea
GET  /projects  — list the current user's projects (recent-first, capped)
"""

from typing import Sequence

from fastapi import APIRouter

from app.core.security import CurrentUserDep
from app.database.session import SessionDep
from app.models.project import Project
from app.models.user import User
from app.schemas.project import ProjectCreate, ProjectRead
from sqlmodel import select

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
def create_project(
    payload: ProjectCreate,
    current_user: CurrentUserDep,
    session: SessionDep,
) -> Project:
    """Create a new project owned by the authenticated user.

    The ``user_id`` is set from the verified JWT — never from the request body.
    The project title is derived from ``payload.title`` (the raw idea text).
    """
    title = _title_from_idea(payload.title)

    project = Project(
        user_id=current_user.id,
        title=title,
    )
    session.add(project)
    session.commit()
    session.refresh(project)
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
