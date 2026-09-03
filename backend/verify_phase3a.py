"""Phase 3A verification harness — database foundation & schema persistence.

NO LLM is invoked here. This script exercises the existing database schema
(the four AXIOM tables) and the new persistence service
(``app.services.persistence``) using fully synthetic, pre-baked Pydantic
results for each of the five artifacts, then proves a lossless round-trip and
the User -> Project -> WorkflowRun -> Artifact ownership / FK chain.

It requires a reachable PostgreSQL (Supabase) database with the schema migrated
to head. Database settings are read from ``.env`` (see ``app.core.config``).

Run from ``backend/``:
    & .venv\\Scripts\\python verify_phase3a.py

The script creates and then deletes its own test rows (a single throwaway user,
one project, one workflow run, and five artifacts). It exits 0 on success and
1 on any assertion failure.
"""

from __future__ import annotations

from uuid import uuid4

from sqlmodel import Session

from app.database.session import engine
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

PASS = []
FAIL = []


def check(name: str, ok: bool, detail: str = "") -> None:
    (PASS if ok else FAIL).append(name)
    status = "PASS" if ok else "FAIL"
    print(f"[{status}] {name}" + (f" | {detail}" if detail else ""))


def track(created: list, obj) -> None:
    """Record a created row as (model class, primary key) while it is still live.

    The scalar PK is captured at creation time because the row becomes expired
    after the next ``commit()`` and detached once its request session closes —
    reading ``id`` later (e.g. during cleanup) would otherwise raise a
    ``DetachedInstanceError``.
    """
    created.append((type(obj), obj.id))



def synthetic_samples() -> dict[ArtifactType, object]:
    """Synthetic-but-structurally-complete results for all five artifact types."""
    research = ResearchResult(
        papers=[
            {
                "title": "Synthetic paper A",
                "authors": ["A. Author"],
                "publication_date": "2023",
                "publisher": "Test Press",
                "url": "https://example.com/a",
                "source_type": "journal",
                "summary": "A synthetic source.",
                "context": None,
                "problem": None,
                "findings": ["Finding one"],
                "relevance": "Relevant to the project.",
            }
        ]
    )
    dataset = DatasetResult(
        datasets=[
            {
                "name": "Synthetic dataset B",
                "provider": "Test Org",
                "url": "https://example.com/b",
                "description": "A synthetic dataset.",
                "use_case": "Model input",
                "domain": "NLP",
                "size": "10 GB",
                "format": "CSV",
                "license": "CC0",
                "characteristics": ["Clean"],
                "relevance": "Relevant to the project.",
                "access_info": None,
            }
        ]
    )
    architecture = ArchitectureResult(
        candidates=[
            {
                "style": "layered",
                "overview": "A synthetic architecture.",
                "components": [],
                "data_flow": [],
                "decisions": [],
            }
        ],
        selected_architecture={
            "style": "layered",
            "overview": "A synthetic architecture.",
            "components": [],
            "data_flow": [],
            "decisions": [],
        },
        selection_reason="Only candidate.",
    )
    roadmap = RoadmapResult(
        project_goal="Build a demo.",
        overview="A three-phase roadmap.",
        phases=[
            {
                "phase_number": 1,
                "title": "Setup",
                "description": "Set up tooling.",
                "goal": "Ready environment.",
                "reason": "Foundation.",
                "prerequisites": [],
                "steps": [
                    {
                        "step_number": 1,
                        "title": "Init repo",
                        "explanation": "Create the repository.",
                        "tasks": ["git init"],
                        "reason": "Start.",
                        "expected_result": "A repo.",
                        "completion_criteria": "Repo exists.",
                    }
                ],
                "completion_criteria": "Setup done.",
            }
        ],
    )
    system_design = SystemDesignResult(
        diagram_type="class",
        mermaid_code="classDiagram\n    class Foo",
        explanation="A synthetic class diagram.",
    )
    return {
        ArtifactType.RESEARCH_PAPERS: research,
        ArtifactType.DATASETS: dataset,
        ArtifactType.ARCHITECTURE: architecture,
        ArtifactType.ROADMAP: roadmap,
        ArtifactType.DIAGRAM: system_design,
    }


def main() -> int:
    print("=== AXIOM Phase 3A verification ===")

    # --- 0. Registry completeness: every artifact type maps to a schema -----
    expected_types = {
        ArtifactType.RESEARCH_PAPERS,
        ArtifactType.DATASETS,
        ArtifactType.ARCHITECTURE,
        ArtifactType.ROADMAP,
        ArtifactType.DIAGRAM,
    }
    check(
        "registry covers all five artifact types",
        set(ARTIFACT_SCHEMA_BY_TYPE) == expected_types,
        "=".join(sorted(t.value for t in ARTIFACT_SCHEMA_BY_TYPE)),
    )
    check(
        "ROADMAP maps to roadmap_detail.RoadmapResult",
        ARTIFACT_SCHEMA_BY_TYPE[ArtifactType.ROADMAP] is RoadmapResult,
    )
    check(
        "DIAGRAM maps to SystemDesignResult",
        ARTIFACT_SCHEMA_BY_TYPE[ArtifactType.DIAGRAM] is SystemDesignResult,
    )

    # --- 1. Ownership chain: create User -> Project -> WorkflowRun -> artifacts
    created: list = []
    try:
        with Session(engine) as session:
            # Insert + commit the synthetic User FIRST so the row is physically
            # present in `users` before any Project references it. PostgreSQL
            # validates `projects.user_id -> users.id` immediately (per-row),
            # so the owning user must be committed before the project insert.
            user = User(id=uuid4(), full_name="Phase3A Verify")
            session.add(user)
            session.commit()
            session.refresh(user)
            track(created, user)

            # The owning user now exists; create the project that references it.
            project = Project(user_id=user.id, title="Phase3A verify project", idea="verify idea")
            session.add(project)
            session.commit()
            session.refresh(project)
            track(created, project)

            run = create_workflow_run(session, project.id)
            track(created, run)
            check(
                "workflow_run created PENDING",
                run.status == WorkflowRunStatus.PENDING and run.started_at is None,
                f"status={run.status}",
            )

            run = start_workflow_run(session, run)
            check(
                "workflow_run transitioned RUNNING with started_at",
                run.status == WorkflowRunStatus.RUNNING and run.started_at is not None,
            )

            # Persist all five artifact types from the synthetic samples.
            samples = synthetic_samples()
            artifacts: dict[ArtifactType, Artifact] = {}
            for artifact_type, result in samples.items():
                art = persist_artifact(
                    session,
                    run,
                    artifact_type=artifact_type,
                    produced_by_agent=artifact_type.value,
                    title=f"verification-{artifact_type.value}",
                    result=result,
                )
                artifacts[artifact_type] = art
                track(created, art)

            check(
                "five artifacts persisted (one per type)",
                len(artifacts) == 5,
                "=".join(sorted(a.artifact_type.value for a in artifacts.values())),
            )

            # FK wiring: artifact.project_id must equal the run's project, and
            # artifact.workflow_run_id must equal the run id.
            fk_ok = all(
                a.project_id == run.project_id and a.workflow_run_id == run.id
                for a in artifacts.values()
            )
            check("artifact project_id + workflow_run_id FK wiring correct", fk_ok)
            check(
                "artifact.project_id resolves to owner project",
                all(
                    session.get(Project, a.project_id).id == project.id
                    for a in artifacts.values()
                ),
            )

            # Ownership boundary (conceptual check): the artifact's project
            # belongs to the user we created, so the chain resolves to `user`.
            owner = session.get(User, project.user_id)
            check("project.user_id chain resolves to owning user", owner is not None and owner.id == user.id)

            # --- 2. Lossless round-trip for every artifact type -------
            roundtrip_failures = []
            for artifact_type, result in samples.items():
                restored = read_artifact_content(artifacts[artifact_type])
                if restored.model_dump(mode="json") != result.model_dump(mode="json"):
                    roundtrip_failures.append(artifact_type.value)
            check(
                "all artifact types round-trip losslessly",
                not roundtrip_failures,
                "bad=" + ",".join(roundtrip_failures) if roundtrip_failures else "all 5 OK",
            )

            # JSONB storage: content is a plain JSON-serializable dict.
            first_type = ArtifactType.RESEARCH_PAPERS
            content = artifacts[first_type].content
            check(
                "artifact content is a JSON-serializable dict",
                isinstance(content, dict) and "papers" in content,
                f"content keys={sorted(content.keys())}",
            )

            # --- 3. Finalize run as COMPLETED -------------------------
            run = finalize_workflow_run(
                session,
                run,
                executed_agents=[
                    "knowledge_node",
                    "dataset_node",
                    "architecture_node",
                    "roadmap_node",
                    "system_design_node",
                ],
            )
            check(
                "workflow_run finalized COMPLETED with timestamps + agents",
                run.status == WorkflowRunStatus.COMPLETED
                and run.completed_at is not None
                and len(run.executed_agents) == 5,
                f"agents={len(run.executed_agents)}",
            )

            # --- 4. FAILED path records error_message -----------------
            bad_run = create_workflow_run(session, project.id)
            track(created, bad_run)
            bad_run = start_workflow_run(session, bad_run)
            bad_run = finalize_workflow_run(
                session, bad_run, status=WorkflowRunStatus.FAILED, error_message="synthetic failure"
            )
            check(
                "workflow_run FAILED records error_message",
                bad_run.status == WorkflowRunStatus.FAILED
                and bad_run.error_message == "synthetic failure"
                and bad_run.completed_at is not None,
            )

    except Exception as exc:  # pragma: no cover - defensive cleanup
        check("run completed without exception", False, f"{type(exc).__name__}: {exc}")

    finally:
        # --- Cleanup: delete artifacts, runs, project, user ----------
        # Created rows are tracked as (model class, primary key) tuples captured
        # while each row was live, so cleanup can delete by PK in a fresh session
        # (never on an expired/detached ORM instance) and in FK order: children
        # before parents.
        try:
            with Session(engine) as session:
                # Children first: Artifact -> WorkflowRun -> Project -> User.
                for model, obj_id in reversed(created):
                    obj = session.get(model, obj_id)
                    if obj is not None:
                        session.delete(obj)
                session.commit()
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
