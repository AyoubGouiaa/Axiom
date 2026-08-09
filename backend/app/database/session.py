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


def get_session() -> Generator[Session, None, None]:
    """Yield a request-scoped session.

    FastAPI resolves the generator per request: the session is created
    here, handed to the endpoint, and the `with` block closes it after
    the response is sent (rolling back any uncommitted work).
    """
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]
