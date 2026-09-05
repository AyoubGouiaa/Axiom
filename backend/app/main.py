from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.auth import router as auth_router
from app.api.routes.llm import router as llm_router
from app.api.routes.projects import router as projects_router
from app.api.routes.workflow_runs import router as workflow_runs_router
from app.api.routes.workflow_stream import router as workflow_stream_router
from app.core.config import settings
from app.database.session import ensure_cancelled_enum

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    debug=settings.debug,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix=settings.api_v1_prefix)
app.include_router(projects_router, prefix=settings.api_v1_prefix)
app.include_router(workflow_runs_router, prefix=settings.api_v1_prefix)
app.include_router(workflow_stream_router, prefix=settings.api_v1_prefix)
app.include_router(llm_router, prefix=settings.api_v1_prefix)


@app.on_event("startup")
def _startup():
    ensure_cancelled_enum()


@app.get("/")
def root():
    return {"message": "Axiom Backend Running"}
