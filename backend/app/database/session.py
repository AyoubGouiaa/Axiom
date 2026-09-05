from collections.abc import Generator
from typing import Annotated

from fastapi import Depends
from sqlmodel import Session, create_engine

from app.core.config import settings

engine = create_engine(
    settings.database_url,
    echo=settings.debug,
    pool_pre_ping=True,
)


def ensure_cancelled_enum() -> None:
    """Add CANCELLED to the workflow_run_status PostgreSQL enum if missing.

    SQLModel's create_all does not alter existing enum types. This runs once
    at startup and is idempotent.
    """
    from sqlalchemy import text

    with Session(engine) as s:
        try:
            s.execute(
                text(
                    "ALTER TYPE workflow_run_status "
                    "ADD VALUE IF NOT EXISTS 'CANCELLED'"
                )
            )
            s.commit()
        except Exception:
            # Enum type may not exist yet (fresh DB) or already has the value.
            s.rollback()


def get_session() -> Generator[Session, None, None]:
    """Yield a request-scoped session.

    FastAPI resolves the generator per request: the session is created
    here, handed to the endpoint, and the `with` block closes it after
    the response is sent (rolling back any uncommitted work).
    """
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]
