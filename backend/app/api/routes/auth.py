"""Authentication endpoints.

Signup/login/session management are owned by Supabase Auth and handled by
the frontend. This router only validates the user's Bearer access token and
exposes the authenticated application profile.
"""

from fastapi import APIRouter

from app.core.security import CurrentUserDep
from app.models.user import User
from app.schemas.user import UserRead

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/me", response_model=UserRead)
def get_me(current_user: CurrentUserDep) -> User:
    """Return the authenticated user's application profile."""
    return current_user
