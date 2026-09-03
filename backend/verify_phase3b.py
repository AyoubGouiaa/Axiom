"""Phase 3B verification — real workflow execution + persistence + API.

Uses the REAL database (Supabase/Postgres) and, for the success path, the REAL
LangGraph workflow executing against the configured LLM (Ollama). Authentication
is simulated through FastAPI's standard ``dependency_overrides`` hook so the
full HTTP request path (routing, ownership checks, response schemas) is
exercised without minting a Supabase JWT — the exact same ``User`` object the
real ``CurrentUserDep`` would produce.

Run from ``backend/``:
    & .venv\\Scripts\\python verify_phase3b.py [--no-workflow]

``--no-workflow`` skips the real LLM execution (used when the LLM is
unavailable); without it the script runs the real workflow for the success path.

Exit code 0 = all checks passed; 1 = any check failed.
"""

from __future__ import annotations

import sys
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from sqlmodel import select

import app.api.routes.workflow_runs as wf_routes
from app.core.security import get_current_user
from app.database.session import Session, engine
from app.main import app
from app.models.artifact import Artifact, ArtifactType
from app.models.project import Project
from app.models.user import User
from app.models.workflow_run import WorkflowRun, WorkflowRunStatus
from app.services.persistence import (
    ARTIFACT_SCHEMA_BY_TYPE,
    create_workflow_run,
    finalize_workflow_run,
    read_artifact_content,
    start_workflow_run,
)

PASS: list[str] = []
FAIL: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    (PASS if ok else FAIL).append(name)
    status = "PASS" if ok else "FAIL"
    print(f"[{status}] {name}" + (f" | {detail}" if detail else ""))


def track(created: list, obj) -> None:
    created.append((type(obj), obj.id))


def to_uuid(value):
    try:
        return UUID(value)
    except Exception:
        return None


# A mutable auth slot read by the dependency override (switched per request).
_AUTH: dict = {"user": None}


def _auth_override():
    return _AUTH["user"]


def make_user(session: Session, name: str) -> User:
    u = User(id=uuid4(), full_name=name)
    session.add(u)
    session.commit()
    session.refresh(u)
    return u


def make_project(session: Session, user: User, idea: str) -> Project:
    p = Project(user_id=user.id, title=idea[:40], idea=idea)
    session.add(p)
    session.commit()
    session.refresh(p)
    return p


def main() -> int:
    run_workflow = "--no-workflow" not in sys.argv
    print("=== AXIOM Phase 3B verification ===")
    if not run_workflow:
        print("   (--no-workflow: skipping real LLM execution)")

    app.dependency_overrides[get_current_user] = _auth_override
    created: list = []
    succeeded: bool = False

    try:
        # ---------------------------------------------------------------
        # SETUP: two real users + one project each (for ownership isolation).
        # ---------------------------------------------------------------
        with Session(engine, expire_on_commit=False) as s:
            user_a = make_user(s, "Phase3B User A")
            track(created, user_a)
            user_b = make_user(s, "Phase3B User B")
            track(created, user_b)
            proj_a = make_project(s, user_a, "Phase3B project A: student data matching web app")
            track(created, proj_a)
            proj_b = make_project(s, user_b, "Phase3B project B")
            track(created, proj_b)

        # ---------------------------------------------------------------
        # PART 1 — Database + persistence service lifecycle (service-level).
        # ---------------------------------------------------------------
        with Session(engine, expire_on_commit=False) as s:
            run_a = create_workflow_run(s, proj_a.id)
            track(created, run_a)
            check(
                "workflow_run created PENDING",
                run_a.status == WorkflowRunStatus.PENDING and run_a.started_at is None,
            )
            run_a = start_workflow_run(s, run_a)
            check(
                "workflow_run RUNNING with started_at",
                run_a.status == WorkflowRunStatus.RUNNING and run_a.started_at is not None,
            )
            run_a = finalize_workflow_run(
                s,
                run_a,
                executed_agents=["knowledge", "dataset", "architecture", "roadmap", "system_design"],
            )
            check(
                "workflow_run COMPLETED with timestamps + agents",
                run_a.status == WorkflowRunStatus.COMPLETED
                and run_a.completed_at is not None
                and len(run_a.executed_agents) == 5,
            )

        # ---------------------------------------------------------------
        # PART 4 — Failure path: force run_workflow to raise -> FAILED.
        # ---------------------------------------------------------------
        original_run_workflow = wf_routes.run_workflow

        async def _boom(idea: str):
            raise RuntimeError("synthetic downstream failure")

        wf_routes.run_workflow = _boom
        _AUTH["user"] = user_b
        with TestClient(app) as client:
            resp_fail = client.post(f"/api/v1/projects/{proj_b.id}/workflow-runs")
        wf_routes.run_workflow = original_run_workflow

        check(
            "failure POST returns 5xx",
            resp_fail.status_code == 500,
            f"http={resp_fail.status_code}",
        )
        with Session(engine, expire_on_commit=False) as s:
            failed_run = s.exec(
                select(WorkflowRun)
                .where(WorkflowRun.project_id == proj_b.id)
                .order_by(WorkflowRun.created_at.desc())
            ).first()
            if failed_run is not None:
                track(created, failed_run)
            check(
                "failed run recorded FAILED + completed_at + error_message",
                failed_run is not None
                and failed_run.status == WorkflowRunStatus.FAILED
                and failed_run.completed_at is not None
                and bool(failed_run.error_message),
                f"status={failed_run.status}" if failed_run else "run missing",
            )

        # ---------------------------------------------------------------
        # PART 2 — Real end-to-end success (real LangGraph + real LLM).
        # ---------------------------------------------------------------
        if not run_workflow:
            check("real workflow execution skipped (--no-workflow)", True)
        else:
            print("\n   Running REAL LangGraph workflow (uses the LLM) ...")
            with TestClient(app) as client:
                _AUTH["user"] = user_a
                resp_ok = client.post(f"/api/v1/projects/{proj_a.id}/workflow-runs")

            check(
                "real workflow POST returns 201",
                resp_ok.status_code == 201,
                f"http={resp_ok.status_code} body={resp_ok.text[:120] if resp_ok.status_code != 201 else ''}",
            )
            if resp_ok.status_code != 201:
                error_detail = resp_ok.json().get("detail", "") if resp_ok.content else ""
                print(f"      async line detail: {str(error_detail)[:200]}")
            else:
                body = resp_ok.json()
                run_id = to_uuid(body["id"])
                check(
                    "POST response is COMPLETED WorkflowRunRead",
                    body.get("status") == "COMPLETED" and body.get("completed_at") is not None,
                    f"status={body.get('status')}",
                )
                with Session(engine, expire_on_commit=False) as s:
                    real_run = s.get(WorkflowRun, run_id)
                    if real_run is not None:
                        track(created, real_run)

                # GET workflow-runs for project A (as owner A).
                with TestClient(app) as client:
                    runs_resp = client.get(f"/api/v1/projects/{proj_a.id}/workflow-runs")
                runs = runs_resp.json() if runs_resp.status_code == 200 else []
                check(
                    "GET workflow-runs returns project A's run",
                    runs_resp.status_code == 200
                    and real_run is not None
                    and str(real_run.id) in {r["id"] for r in runs},
                    f"count={len(runs)}",
                )

                # GET artifacts for the real run (as owner A).
                with TestClient(app) as client:
                    arts_resp = client.get(
                        f"/api/v1/projects/{proj_a.id}/workflow-runs/{body['id']}/artifacts"
                    )
                arts = arts_resp.json() if arts_resp.status_code == 200 else []
                art_types = sorted(a["artifact_type"] for a in arts)
                check(
                    "GET artifacts returns all 5 artifact types",
                    arts_resp.status_code == 200
                    and set(art_types)
                    == {"RESEARCH_PAPERS", "DATASETS", "ARCHITECTURE", "ROADMAP", "DIAGRAM"},
                    f"types={art_types}",
                )
                check(
                    "artifacts reference correct project + run",
                    all(
                        a["project_id"] == str(proj_a.id)
                        and a["workflow_run_id"] == body["id"]
                        for a in arts
                    ),
                )

                # Structure: reconstruct each real artifact with its Pydantic schema.
                struct_fail: list[str] = []
                with Session(engine, expire_on_commit=False) as s:
                    for a in arts:
                        art = s.get(Artifact, to_uuid(a["id"]))
                        if art is None:
                            struct_fail.append(a["artifact_type"])
                            continue
                        track(created, art)
                        restored = read_artifact_content(art)
                        schema = ARTIFACT_SCHEMA_BY_TYPE[art.artifact_type]
                        if not isinstance(restored, schema):
                            struct_fail.append(art.artifact_type.value)
                check(
                    "all real artifacts reconstruct to their Pydantic schema",
                    not struct_fail,
                    "bad=" + ",".join(struct_fail) if struct_fail else "all 5 OK",
                )

                # -------------------------------------------------------
                # PART 3 — Ownership isolation (user B must NOT see A's data).
                # -------------------------------------------------------
                _AUTH["user"] = user_b
                with TestClient(app) as client:
                    wrong_runs = client.get(f"/api/v1/projects/{proj_a.id}/workflow-runs")
                    wrong_arts = client.get(
                        f"/api/v1/projects/{proj_a.id}/workflow-runs/{body['id']}/artifacts"
                    )
                    own_runs = client.get(f"/api/v1/projects/{proj_b.id}/workflow-runs")
                check(
                    "user B cannot list user A's workflow runs (404)",
                    wrong_runs.status_code == 404,
                    f"http={wrong_runs.status_code}",
                )
                check(
                    "user B cannot fetch user A's artifacts (404)",
                    wrong_arts.status_code == 404,
                    f"http={wrong_arts.status_code}",
                )
                check(
                    "ownership isolation does not break user B's own data",
                    own_runs.status_code == 200,
                    f"http={own_runs.status_code}",
                )
                succeeded = True

        if not succeeded and run_workflow:
            check("real workflow produced a COMPLETED run", False, "workflow POST did not succeed")

    except Exception as exc:  # pragma: no cover - defensive
        check("verification ran without exception", False, f"{type(exc).__name__}: {exc}")

    finally:
        app.dependency_overrides.clear()
        try:
            with Session(engine, expire_on_commit=False) as s:
                for model, obj_id in reversed(created):
                    obj = s.get(model, obj_id)
                    if obj is not None:
                        s.delete(obj)
                s.commit()
            check("cleanup removed test rows", True)
        except Exception as exc:  # pragma: no cover
            check("cleanup removed test rows", False, f"{type(exc).__name__}: {exc}")

    print(f"\n=== RESULT: {len(PASS)} passed, {len(FAIL)} failed ===")
    if FAIL:
        print("Failures:")
        for name in FAIL:
            print(f"  - {name}")
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
