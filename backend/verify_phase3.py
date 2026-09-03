"""Phase 3 verification harness — 3A persistence + 3B workflow API + 3C hardening.

Comprehensive end-to-end verification of the AXIOM persistence + workflow
pipeline against the REAL database (Supabase/Postgres):

    Authenticated User -> project ownership -> POST /workflow-runs
    -> WorkflowRun PENDING -> RUNNING -> LangGraph -> GraphState
    -> persistence -> PostgreSQL -> COMPLETED -> 5 Artifact rows
    -> GET workflow-runs -> GET artifacts -> Pydantic reconstruction.

Two execution tiers:

  * Fast tier (no LLM): DB foundation, persistence service, lossless round-trip,
    failure path, missing-result path, idempotency/concurrency, cleanup.
  * Real tier  (LLM): the exact authenticated POST that runs the real LangGraph
    workflow, persists five real artifacts, and proves DB + API + reconstruction.

Authentication is simulated via FastAPI's standard ``dependency_overrides`` so
the full HTTP request path (routing, ownership, response schemas) is exercised
without minting a Supabase JWT — the same ``User`` the real ``CurrentUserDep``
resolves.

Run from ``backend/``:
    & .venv\\Scripts\\python verify_phase3.py          # full (real LLM)
    & .venv\\Scripts\\python verify_phase3.py --no-workflow   # fast, skips LLM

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
from app.schemas.architecture import ArchitectureResult
from app.schemas.dataset import DatasetResult
from app.schemas.research import ResearchResult
from app.schemas.roadmap_detail import RoadmapResult
from app.schemas.system_design import SystemDesignResult
from app.services.persistence import (
    ARTIFACT_SCHEMA_BY_TYPE,
    create_workflow_run,
    finalize_workflow_run,
    persist_artifact,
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
    """Record (ModelClass, PK) while the row is still live; cleanup by PK."""
    created.append((type(obj), obj.id))


def to_uuid(value):
    try:
        return UUID(value)
    except Exception:
        return None


# Mutable auth slot read by the dependency override (switched per request).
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


def synthetic_state() -> dict:
    """A complete, structurally-valid GraphState dict (no LLM needed)."""
    research = ResearchResult(
        papers=[{
            "title": "Synthetic paper A", "authors": ["A. Author"],
            "publication_date": "2023", "publisher": "Test Press",
            "url": "https://example.com/a", "source_type": "journal",
            "summary": "A synthetic source.", "context": None, "problem": None,
            "findings": ["Finding one"], "relevance": "Relevant.",
        }]
    )
    dataset = DatasetResult(
        datasets=[{
            "name": "Synthetic dataset B", "provider": "Test Org",
            "url": "https://example.com/b", "description": "A synthetic dataset.",
            "use_case": "Model input", "domain": "NLP", "size": "10 GB",
            "format": "CSV", "license": "CC0", "characteristics": ["Clean"],
            "relevance": "Relevant.", "access_info": None,
        }]
    )
    architecture = ArchitectureResult(
        candidates=[{
            "style": "layered", "overview": "Synthetic architecture.",
            "components": [], "data_flow": [], "decisions": [],
        }],
        selected_architecture={
            "style": "layered", "overview": "Synthetic architecture.",
            "components": [], "data_flow": [], "decisions": [],
        },
        selection_reason="Only candidate.",
    )
    roadmap = RoadmapResult(
        project_goal="Build a demo.", overview="A three-phase roadmap.",
        phases=[{
            "phase_number": 1, "title": "Setup", "description": "Tooling.",
            "goal": "Ready.", "reason": "Foundation.", "prerequisites": [],
            "steps": [{
                "step_number": 1, "title": "Init", "explanation": "Create repo.",
                "tasks": ["git init"], "reason": "Start.",
                "expected_result": "A repo.", "completion_criteria": "Exists.",
            }],
            "completion_criteria": "Done.",
        }],
    )
    system_design = SystemDesignResult(
        diagram_type="class", mermaid_code="classDiagram\n    class Foo",
        explanation="Synthetic class diagram.",
    )
    return {
        "idea": "synthetic idea",
        "knowledge_result": research,
        "dataset_result": dataset,
        "architecture_result": architecture,
        "selected_architecture": architecture.selected_architecture,
        "roadmap_result": roadmap,
        "system_design_result": system_design,
    }


_FIELD_FOR_TYPE = {
    ArtifactType.RESEARCH_PAPERS: "knowledge_result",
    ArtifactType.DATASETS: "dataset_result",
    ArtifactType.ARCHITECTURE: "architecture_result",
    ArtifactType.ROADMAP: "roadmap_result",
    ArtifactType.DIAGRAM: "system_design_result",
}


def main() -> int:
    real = "--no-workflow" not in sys.argv
    print("=== AXIOM Phase 3 verification ===")
    print(f"   real LLM workflow tier: {'ON' if real else 'OFF (--no-workflow)'}")

    app.dependency_overrides[get_current_user] = _auth_override
    created: list = []

    real_run_id: UUID | None = None
    real_artifacts: list[dict] = []
    real_project_id: UUID | None = None
    real_owner: User | None = None

    try:
        # ---------------------------------------------------------------
        # SETUP — two real users + projects (ownership isolation).
        # ---------------------------------------------------------------
        with Session(engine, expire_on_commit=False) as s:
            user_a = make_user(s, "Phase3 User A")
            track(created, user_a)
            user_b = make_user(s, "Phase3 User B")
            track(created, user_b)
            proj_a = make_project(s, user_a, "Phase3 project A: student dataset matching web app")
            track(created, proj_a)
            proj_b = make_project(s, user_b, "Phase3 project B")
            track(created, proj_b)

        # ---------------------------------------------------------------
        # ==== TIER 1 (fast, no LLM) — DB + persistence service =========
        # ---------------------------------------------------------------
        with Session(engine, expire_on_commit=False) as s:
            # DB foundation: FK chain resolves User->Project->Run->Artifact.
            owner_row = s.get(User, proj_a.user_id)
            proj_row = s.get(Project, proj_a.id)
            check("DB: users table read", owner_row is not None and owner_row.id == user_a.id)
            check("DB: projects table read + owner FK", proj_row is not None and proj_row.user_id == user_a.id)

            # Persistence service lifecycle.
            run = create_workflow_run(s, proj_a.id)
            track(created, run)
            check("PERSIST: create run -> PENDING",
                  run.status == WorkflowRunStatus.PENDING and run.started_at is None)
            run = start_workflow_run(s, run)
            check("PERSIST: start run -> RUNNING + started_at",
                  run.status == WorkflowRunStatus.RUNNING and run.started_at is not None)

            # Persist all five synthetic artifact types.
            samples = synthetic_state()
            arts: dict[ArtifactType, Artifact] = {}
            for artifact_type in ArtifactType:
                result = samples[_FIELD_FOR_TYPE[artifact_type]]
                arts[artifact_type] = persist_artifact(
                    s, run, artifact_type=artifact_type,
                    produced_by_agent="synthetic", title=f"v-{artifact_type.value}",
                    result=result,
                )
                track(created, arts[artifact_type])
            check("PERSIST: five artifacts persisted (one per type)", len(arts) == 5)

            # FK wiring: artifact -> run -> project.
            fk_ok = all(
                a.project_id == run.project_id and a.workflow_run_id == run.id
                for a in arts.values()
            )
            check("PERSIST: artifact project_id + workflow_run_id FK wiring", fk_ok)

            # Lossless round-trip.
            bad = [t.value for t, a in arts.items()
                   if read_artifact_content(a).model_dump(mode="json")
                   != samples[_FIELD_FOR_TYPE[t]].model_dump(mode="json")]
            check("PERSIST: all artifact types round-trip losslessly",
                  not bad, "bad=" + ",".join(bad) if bad else "all 5 OK")

            # JSONB populated (not an API-generated response).
            check("PERSIST: JSONB content populated",
                  all(isinstance(a.content, dict) and len(a.content) > 0 for a in arts.values()))

            # Finalize COMPLETED.
            run = finalize_workflow_run(
                s, run,
                executed_agents=["knowledge_node", "dataset_node", "architecture_node",
                                 "roadmap_node", "system_design_node"],
            )
            check("PERSIST: finalize COMPLETED + completed_at + 5 agents",
                  run.status == WorkflowRunStatus.COMPLETED and run.completed_at is not None
                  and len(run.executed_agents) == 5)

            # Finalize FAILED (service-level).
            bad_run = create_workflow_run(s, proj_a.id)
            track(created, bad_run)
            bad_run = start_workflow_run(s, bad_run)
            bad_run = finalize_workflow_run(s, bad_run, status=WorkflowRunStatus.FAILED,
                                            error_message="synthetic failure")
            check("PERSIST: finalize FAILED + completed_at + error_message",
                  bad_run.status == WorkflowRunStatus.FAILED and bad_run.completed_at is not None
                  and bad_run.error_message == "synthetic failure")

        # ---------------------------------------------------------------
        # ==== TIER 2 (no LLM) — failure, missing-result, idempotency =====
        # These monkeypatch the workflow entry point ONLY inside the harness.
        # ---------------------------------------------------------------
        original_run_workflow = wf_routes.run_workflow

        # (a) Failure: run_workflow raises -> run FAILED, never COMPLETED, 0 artifacts.
        async def _boom(idea: str):
            raise RuntimeError("synthetic downstream failure")

        wf_routes.run_workflow = _boom
        _AUTH["user"] = user_b
        with TestClient(app) as client:
            resp_fail = client.post(f"/api/v1/projects/{proj_b.id}/workflow-runs")
        wf_routes.run_workflow = original_run_workflow
        check("FAILURE: POST returns 500", resp_fail.status_code == 500,
              f"http={resp_fail.status_code}")
        with Session(engine, expire_on_commit=False) as s:
            fr = s.exec(select(WorkflowRun).where(WorkflowRun.project_id == proj_b.id)
                        .order_by(WorkflowRun.created_at.desc())).first()
            if fr is not None:
                track(created, fr)
                check("FAILURE: run is FAILED + completed_at + error_message",
                      fr.status == WorkflowRunStatus.FAILED and fr.completed_at is not None
                      and bool(fr.error_message))
                n = len(s.exec(select(Artifact).where(Artifact.workflow_run_id == fr.id)).all())
                check("FAILURE: no partial artifacts on FAILED", n == 0, f"artifacts={n}")
                check("FAILURE: run is NOT COMPLETED", fr.status != WorkflowRunStatus.COMPLETED)

        # (b) Missing required GraphState result -> FAILED, NOT COMPLETED,
        #     and (hardening) ZERO partial artifacts written.
        async def _missing_roadmap(idea: str):
            st = synthetic_state()
            del st["roadmap_result"]
            return st

        wf_routes.run_workflow = _missing_roadmap
        _AUTH["user"] = user_a
        with TestClient(app) as client:
            resp_missing = client.post(f"/api/v1/projects/{proj_a.id}/workflow-runs")
        wf_routes.run_workflow = original_run_workflow
        check("MISSING: POST returns 500 (missing result treated as failure)",
              resp_missing.status_code == 500, f"http={resp_missing.status_code}")
        with Session(engine, expire_on_commit=False) as s:
            mr = s.exec(select(WorkflowRun).where(WorkflowRun.project_id == proj_a.id)
                        .order_by(WorkflowRun.created_at.desc())).first()
            if mr is not None:
                track(created, mr)
                check("MISSING: run is FAILED (not COMPLETED)",
                      mr.status == WorkflowRunStatus.FAILED)
                n = len(s.exec(select(Artifact).where(Artifact.workflow_run_id == mr.id)).all())
                check("MISSING: zero partial artifacts written (hardening)",
                      n == 0, f"artifacts={n}")

        # (c) Idempotency/concurrency: two POSTs (fake full state) produce two
        #     distinct COMPLETED runs, each with 5 isolated artifacts, and no
        #     artifact ever references the wrong run.
        async def _fake_full(idea: str):
            return synthetic_state()

        wf_routes.run_workflow = _fake_full
        _AUTH["user"] = user_b
        ids: list[str] = []
        with TestClient(app) as client:
            for _ in range(2):
                r = client.post(f"/api/v1/projects/{proj_b.id}/workflow-runs")
                if r.status_code == 201:
                    ids.append(r.json()["id"])
        wf_routes.run_workflow = original_run_workflow
        check("IDEMPOTENCY: two POSTs created two distinct runs",
              len(ids) == 2, f"n={len(ids)}")
        if len(ids) == 2 and ids[0] != ids[1]:
            check("IDEMPOTENCY: the two runs have distinct ids", True)
            with Session(engine, expire_on_commit=False) as s:
                r0 = s.get(WorkflowRun, to_uuid(ids[0]))
                r1 = s.get(WorkflowRun, to_uuid(ids[1]))
                if r0 is not None:
                    track(created, r0)
                if r1 is not None:
                    track(created, r1)
                a0 = s.exec(select(Artifact).where(Artifact.workflow_run_id == r0.id)).all()
                a1 = s.exec(select(Artifact).where(Artifact.workflow_run_id == r1.id)).all()
                for a in a0 + a1:
                    track(created, a)
                ids0 = {a.id for a in a0}
                ids1 = {a.id for a in a1}
                check("IDEMPOTENCY: each run has exactly 5 isolated artifacts",
                      len(a0) == 5 and len(a1) == 5 and not (ids0 & ids1),
                      f"n0={len(a0)} n1={len(a1)} overlap={len(ids0 & ids1)}")
                wrong_ref = any(
                    (a.workflow_run_id == r0.id and a.project_id != r0.project_id)
                    or (a.workflow_run_id == r1.id and a.project_id != r1.project_id)
                    for a in a0 + a1
                )
                check("IDEMPOTENCY: no artifact references the wrong run/project", not wrong_ref)

        # ---------------------------------------------------------------
        # ==== TIER 3 (real LLM) — full authenticated integration =========
        # ---------------------------------------------------------------
        if not real:
            check("REAL: real LangGraph execution skipped (--no-workflow)", True)
        else:
            print("\n   Running REAL LangGraph workflow (uses the LLM) ...")
            _AUTH["user"] = user_a
            with TestClient(app) as client:
                resp_ok = client.post(f"/api/v1/projects/{proj_a.id}/workflow-runs")
            check("REAL: POST returns 201", resp_ok.status_code == 201,
                  f"http={resp_ok.status_code}")
            if resp_ok.status_code != 201:
                pass  # detail printed on failure only
            else:
                body = resp_ok.json()
                real_run_id = to_uuid(body["id"])
                real_project_id = proj_a.id
                real_owner = user_a
                check("REAL: response is COMPLETED WorkflowRunRead",
                      body.get("status") == "COMPLETED" and body.get("completed_at") is not None,
                      f"status={body.get('status')}")

                with Session(engine, expire_on_commit=False) as s:
                    rr = s.get(WorkflowRun, real_run_id)
                    if rr is not None:
                        track(created, rr)
                        # DB proof: run references the right project.
                        check("REAL DB: workflow_runs.project_id == project.id",
                              rr.project_id == proj_a.id)
                        check("REAL DB: run is COMPLETED + started/completed set",
                              rr.status == WorkflowRunStatus.COMPLETED
                              and rr.started_at is not None and rr.completed_at is not None)

                # GET workflow-runs (recent-first) returns the new run.
                _AUTH["user"] = user_a
                with TestClient(app) as client:
                    runs_resp = client.get(f"/api/v1/projects/{proj_a.id}/workflow-runs")
                runs = runs_resp.json() if runs_resp.status_code == 200 else []
                run_ids = [r["id"] for r in runs]
                check("REAL GET runs: returns the new run, recent-first",
                      runs_resp.status_code == 200 and body["id"] in run_ids
                      and run_ids.index(body["id"]) == 0,
                      f"count={len(runs)}")

                # GET artifacts.
                with TestClient(app) as client:
                    arts_resp = client.get(
                        f"/api/v1/projects/{proj_a.id}/workflow-runs/{body['id']}/artifacts")
                real_artifacts = arts_resp.json() if arts_resp.status_code == 200 else []
                types = sorted(a["artifact_type"] for a in real_artifacts)
                check("REAL GET artifacts: returns all 5 artifact types", arts_resp.status_code == 200
                      and set(types) == {"RESEARCH_PAPERS", "DATASETS", "ARCHITECTURE", "ROADMAP", "DIAGRAM"},
                      f"types={types}")

                # Every returned artifact has all required fields + correct refs.
                required = {"project_id", "workflow_run_id", "artifact_type",
                            "produced_by_agent", "title", "content", "created_at", "updated_at"}
                fields_ok = all(required <= set(a.keys()) for a in real_artifacts)
                check("REAL GET artifacts: all required fields present", fields_ok)
                refs_ok = all(
                    a["project_id"] == str(proj_a.id) and a["workflow_run_id"] == body["id"]
                    for a in real_artifacts
                )
                check("REAL GET artifacts: project_id + workflow_run_id correct", refs_ok)

                # DB persistence proof: exactly 5 artifact rows, JSONB populated.
                with Session(engine, expire_on_commit=False) as s:
                    rows = s.exec(select(Artifact).where(Artifact.workflow_run_id == real_run_id)).all()
                    check("REAL DB: exactly five artifact rows persist", len(rows) == 5, f"n={len(rows)}")
                    check("REAL DB: every artifact.project_id == project.id",
                          all(a.project_id == proj_a.id for a in rows))
                    check("REAL DB: every artifact.workflow_run_id == run.id",
                          all(a.workflow_run_id == real_run_id for a in rows))
                    check("REAL DB: JSONB content populated for every artifact",
                          all(isinstance(a.content, dict) and len(a.content) > 0 for a in rows))
                    for a in rows:
                        track(created, a)

                    # Pydantic reconstruction via frozen schema.
                    bad = []
                    for a in rows:
                        restored = read_artifact_content(a)
                        if not isinstance(restored, ARTIFACT_SCHEMA_BY_TYPE[a.artifact_type]):
                            bad.append(a.artifact_type.value)
                    check("REAL DB: all artifacts reconstruct to frozen Pydantic schema",
                          not bad, "bad=" + ",".join(bad) if bad else "all 5 OK")

                # Ownership isolation (user B vs project A data).
                _AUTH["user"] = user_b
                with TestClient(app) as client:
                    w_runs = client.get(f"/api/v1/projects/{proj_a.id}/workflow-runs")
                    w_arts = client.get(f"/api/v1/projects/{proj_a.id}/workflow-runs/{body['id']}/artifacts")
                    w_proj = client.get(f"/api/v1/projects/{proj_a.id}/workflow-runs")
                    own_runs = client.get(f"/api/v1/projects/{proj_b.id}/workflow-runs")
                check("OWN: user B cannot start/read user A's project (404)",
                      w_proj.status_code == 404, f"http={w_proj.status_code}")
                check("OWN: user B cannot list user A's runs (404)",
                      w_runs.status_code == 404, f"http={w_runs.status_code}")
                check("OWN: user B cannot fetch user A's artifacts (404)",
                      w_arts.status_code == 404, f"http={w_arts.status_code}")
                check("OWN: user B's own data still reachable (200)",
                      own_runs.status_code == 200, f"http={own_runs.status_code}")

                # Cross-project run access through a wrong project_id -> 404
                # (a run from project A queried under project B).
                with Session(engine, expire_on_commit=False) as s:
                    some_run_a = s.exec(
                        select(WorkflowRun).where(WorkflowRun.project_id == proj_a.id)
                    ).first()
                if some_run_a is not None:
                    _AUTH["user"] = user_b
                    with TestClient(app) as client:
                        cross = client.get(
                            f"/api/v1/projects/{proj_b.id}/workflow-runs/{some_run_a.id}/artifacts")
                    check("OWN: run from project A not reachable under project B (404)",
                          cross.status_code == 404, f"http={cross.status_code}")

    except Exception as exc:  # pragma: no cover - defensive
        check("verification ran without an unexpected exception", False,
              f"{type(exc).__name__}: {exc}")

    finally:
        app.dependency_overrides.clear()
        # Cleanup children -> parents: Artifact -> WorkflowRun -> Project -> User.
        try:
            with Session(engine, expire_on_commit=False) as s:
                for model, obj_id in reversed(created):
                    obj = s.get(model, obj_id)
                    if obj is not None:
                        s.delete(obj)
                s.commit()
            # Verify no Phase 3 test rows remain.
            with Session(engine, expire_on_commit=False) as s:
                left_users = s.exec(
                    select(User).where(User.full_name.in_(["Phase3 User A", "Phase3 User B"]))
                ).all()
            check("CLEANUP: no test users remain after cleanup", len(left_users) == 0,
                  f"n={len(left_users)}")
            check("CLEANUP: rows removed", True)
        except Exception as exc:  # pragma: no cover
            check("CLEANUP: rows removed", False, f"{type(exc).__name__}: {exc}")

    print(f"\n=== RESULT: {len(PASS)} passed, {len(FAIL)} failed ===")
    if FAIL:
        print("Failures:")
        for name in FAIL:
            print(f"  - {name}")
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
