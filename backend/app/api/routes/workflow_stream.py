"""SSE streaming endpoint for live workflow execution events (Phase 2).

Exposes a Server-Sent Events stream that drives (or observes) the execution
of the LangGraph workflow for a specific ``WorkflowRun``. Clients receive
real-time, user-safe execution events (graph/node/agent/tool/edge/execution)
while the backend runs the SAME compiled graph the non-streaming
``start_workflow`` route uses — there is no second execution path.

Idempotency and duplicate-prevention:
    * **PENDING run** — this connection becomes the executor. It claims the
      run (PENDING → RUNNING), executes the graph via ``astream_events``,
      streams events, persists artifacts, and finalizes COMPLETED (or FAILED).
    * **RUNNING run** — another connection is already executing. A single
      ``graph.failed`` informational event is emitted and the connection
      closes cleanly. No duplicate execution occurs.
    * **COMPLETED / FAILED / CANCELLED run** — the stream emits a single
      terminal event summarising the existing outcome without re-executing
      the workflow.

Heartbeats are handled natively by ``sse_starlette`` (``ping=15``), keeping
intermediary proxies alive during long LLM calls.

Routes (same prefix as the existing ``workflow_runs_router``):

    GET  /projects/{project_id}/workflow-runs/{run_id}/stream
    POST /projects/{project_id}/workflow-runs/{run_id}/cancel
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from sse_starlette.sse import EventSourceResponse

from app.core.security import CurrentUserDep
from app.database.session import SessionDep
from app.models.project import Project
from app.models.workflow_run import WorkflowRun, WorkflowRunStatus
from app.schemas.stream import StreamEvent
from app.services.persistence import (
    finalize_workflow_run,
    start_workflow_run,
)
from app.services.streaming import stream_graph_events

from app.api.routes.workflow_runs import (
    _EXECUTED_AGENTS,
    _get_owned_project_or_404,
    _get_owned_run_or_404,
    _persist_graph_state,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/projects/{project_id}/workflow-runs",
    tags=["workflow-stream"],
)

# Heartbeat interval (seconds) forwarded to sse_starlette's built-in pinger.
_HEARTBEAT_INTERVAL = 15

# ---------------------------------------------------------------------------
# Active task registry — maps run_id → asyncio.Task for external cancellation.
# ---------------------------------------------------------------------------
_active_tasks: dict[UUID, asyncio.Task[None]] = {}
_task_lock = asyncio.Lock()


# ────────────────────────────────────────────────────────────────────────────
# Stream endpoints
# ────────────────────────────────────────────────────────────────────────────


@router.get("/{run_id}/stream")
async def stream_workflow(
    project_id: UUID,
    run_id: UUID,
    current_user: CurrentUserDep,
    session: SessionDep,
):
    """Stream real-time workflow execution events for a workflow run.

    Ownership is enforced identically to the existing ``start_workflow`` and
    ``list_run_artifacts`` routes. The run must belong to the authenticated
    user's project. Behavior adapts to the run's current status:

    * PENDING  — claim + execute + stream + persist.
    * RUNNING  — informational close (no duplicate execution).
    * COMPLETED / FAILED / CANCELLED — single terminal event.
    """
    project = _get_owned_project_or_404(project_id, current_user, session)
    run = _get_owned_run_or_404(project_id, run_id, current_user, session)

    # ── Non-PENDING: emit a short informational stream ─────────────────────

    if run.status == WorkflowRunStatus.RUNNING:
        return EventSourceResponse(
            _terminal_stream(
                project.id,
                run.id,
                StreamEvent(
                    type="graph.failed",
                    project_id=project.id,
                    workflow_run_id=run.id,
                    message=(
                        "Workflow is already running on another connection. "
                        "This stream will not duplicate execution."
                    ),
                ),
            ),
            ping=_HEARTBEAT_INTERVAL,
        )

    if run.status == WorkflowRunStatus.COMPLETED:
        return EventSourceResponse(
            _terminal_stream(
                project.id,
                run.id,
                StreamEvent(
                    type="graph.completed",
                    project_id=project.id,
                    workflow_run_id=run.id,
                    message="Workflow already completed; results are available.",
                ),
            ),
            ping=_HEARTBEAT_INTERVAL,
        )

    if run.status == WorkflowRunStatus.CANCELLED:
        return EventSourceResponse(
            _terminal_stream(
                project.id,
                run.id,
                StreamEvent(
                    type="graph.cancelled",
                    project_id=project.id,
                    workflow_run_id=run.id,
                    message="Workflow was cancelled.",
                ),
            ),
            ping=_HEARTBEAT_INTERVAL,
        )

    if run.status == WorkflowRunStatus.FAILED:
        return EventSourceResponse(
            _terminal_stream(
                project.id,
                run.id,
                StreamEvent(
                    type="graph.failed",
                    project_id=project.id,
                    workflow_run_id=run.id,
                    message=(
                        f"Workflow previously failed: "
                        f"{run.error_message or 'unknown error'}"
                    ),
                    **(
                        {"data": {"error": run.error_message}}
                        if run.error_message
                        else {}
                    ),
                ),
            ),
            ping=_HEARTBEAT_INTERVAL,
        )

    # ── PENDING: claim the run, execute, stream, persist ───────────────────

    if run.status != WorkflowRunStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Workflow run is in an unexpected state: {run.status.value}",
        )

    queue: asyncio.Queue[StreamEvent | None] = asyncio.Queue()

    async def _execute_and_persist() -> None:
        """Claim + execute the graph + persist in its own DB session.

        A private session keeps the execution and its persistence independent
        of the request-scoped session, so a client disconnect never interrupts
        finalizing the run. Emits a ``None`` sentinel when fully done.
        """
        from sqlmodel import Session as SQLSession

        from app.database.session import engine

        try:
            with SQLSession(engine) as s:
                run_row = s.get(WorkflowRun, run.id)
                if run_row is None:
                    raise RuntimeError("Workflow run no longer exists")
                if run_row.status != WorkflowRunStatus.PENDING:
                    return  # another connection already claimed it
                project_row = s.get(Project, project_id)
                if project_row is None:
                    raise RuntimeError("Project no longer exists")

                run_row = start_workflow_run(s, run_row)
                try:
                    final_state = await stream_graph_events(
                        project_id=project_row.id,
                        workflow_run_id=run_row.id,
                        idea=project_row.idea,
                        emit=queue.put,  # type: ignore[arg-type]
                    )
                    # Re-check the run is still RUNNING before persisting.
                    # The cancel endpoint may have flipped it to CANCELLED even
                    # if it could not cancel the task itself (registry miss), so
                    # a CANCELLED run must never be persisted or finalized.
                    still_running = await _run_is_running(run.id)
                    if not still_running:
                        return
                    _persist_graph_state(s, run_row, final_state)
                except asyncio.CancelledError:
                    # User cancelled — finalize as CANCELLED, emit terminal
                    # events so the frontend knows, and drop any stale
                    # in-flight activity events so the stream ends cleanly.
                    with SQLSession(engine) as cancel_s:
                        cancel_run = cancel_s.get(WorkflowRun, run.id)
                        if (
                            cancel_run is not None
                            and cancel_run.status == WorkflowRunStatus.RUNNING
                        ):
                            finalize_workflow_run(
                                cancel_s,
                                cancel_run,
                                status=WorkflowRunStatus.CANCELLED,
                            )
                    while not queue.empty():
                        queue.get_nowait()
                    await queue.put(
                        StreamEvent(
                            type="execution.cancelled",
                            project_id=project_id,
                            workflow_run_id=run.id,
                            message="Workflow execution was cancelled.",
                        )
                    )
                    await queue.put(
                        StreamEvent(
                            type="graph.cancelled",
                            project_id=project_id,
                            workflow_run_id=run.id,
                            message="Workflow execution was cancelled.",
                        )
                    )
                    return
                except Exception as exc:  # noqa: BLE001 - finalize FAILED
                    logger.exception("Workflow stream %s failed", run.id)
                    finalize_workflow_run(
                        s,
                        run_row,
                        status=WorkflowRunStatus.FAILED,
                        error_message=f"{type(exc).__name__}: {exc}",
                    )
                    return
                finalize_workflow_run(
                    s,
                    run_row,
                    status=WorkflowRunStatus.COMPLETED,
                    executed_agents=_EXECUTED_AGENTS,
                )
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001 - best-effort finalize FAILED
            logger.exception(
                "Workflow stream %s failed outside execution", run.id
            )
            await _best_effort_fail(run.id, exc)
        finally:
            await queue.put(None)  # sentinel

    _task: asyncio.Task[None] = asyncio.create_task(_execute_and_persist())

    # Register the task so the cancel endpoint can cancel it.
    async with _task_lock:
        _active_tasks[run.id] = _task

    def _on_task_done(_t: asyncio.Task[None]) -> None:
        # Best-effort removal; the event loop is shutting down if this fails.
        try:
            loop = asyncio.get_running_loop()
            loop.call_soon_threadsafe(_active_tasks.pop, run.id, None)
        except RuntimeError:
            _active_tasks.pop(run.id, None)

    _task.add_done_callback(_on_task_done)

    async def _event_generator():
        """Pull StreamEvent objects from the queue and yield them as SSE dicts."""
        try:
            while True:
                event = await queue.get()
                if event is None:
                    break
                yield {
                    "event": "message",
                    "data": event.model_dump_json(),
                    "id": str(uuid.uuid4()),
                }
        finally:
            # Let the execution task finish persisting before we return, and
            # swallow cancellation so a disconnect never aborts finalization.
            if not _task.done():
                try:
                    await asyncio.shield(_task)
                except asyncio.CancelledError:
                    pass

    return EventSourceResponse(_event_generator(), ping=_HEARTBEAT_INTERVAL)


# ────────────────────────────────────────────────────────────────────────────
# Cancel endpoint
# ────────────────────────────────────────────────────────────────────────────


@router.post("/{run_id}/cancel", status_code=200)
async def cancel_workflow(
    project_id: UUID,
    run_id: UUID,
    current_user: CurrentUserDep,
    session: SessionDep,
):
    """Cancel a RUNNING workflow execution.

    Sets the run status to CANCELLED atomically, then cancels the asyncio
    task. If the task already finished, the cancel is a no-op (the run will
    already be COMPLETED/FAILED/CANCELLED). CANCELLED runs are never resumed
    and never treated as valid results.
    """
    _get_owned_project_or_404(project_id, current_user, session)
    run = _get_owned_run_or_404(project_id, run_id, current_user, session)

    if run.status != WorkflowRunStatus.RUNNING:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot cancel a workflow in {run.status.value} state.",
        )

    # Atomically mark as CANCELLED so neither the task nor any concurrent
    # request can treat it as still active.
    from app.utils.time import utcnow

    run.status = WorkflowRunStatus.CANCELLED
    run.completed_at = utcnow()
    run.error_message = "Cancelled by user"
    session.add(run)
    session.commit()

    # Cancel the asyncio task (best-effort; may already be done).
    task = _active_tasks.get(run_id)
    if task is not None and not task.done():
        task.cancel()

    return {"status": "CANCELLED", "run_id": str(run_id)}


# ────────────────────────────────────────────────────────────────────────────
# Helpers
# ────────────────────────────────────────────────────────────────────────────


async def _terminal_stream(
    project_id: UUID,
    run_id: UUID,
    event: StreamEvent,
):
    """Yield a single informational SSE event and close."""
    yield {
        "event": "message",
        "data": event.model_dump_json(),
        "id": str(uuid.uuid4()),
    }


async def _run_is_running(run_id: UUID) -> bool:
    """Return True if the run is currently RUNNING (from a fresh session).

    Used to guard persistence/finalization so a run that was flipped to
    CANCELLED by the cancel endpoint (even when the task could not be found in
    the active-task registry) is never persisted or finalized as COMPLETED.
    """
    from sqlmodel import Session as SQLSession

    from app.database.session import engine

    try:
        with SQLSession(engine) as s:
            run_row = s.get(WorkflowRun, run_id)
            return run_row is not None and run_row.status == WorkflowRunStatus.RUNNING
    except Exception:  # noqa: BLE001 - treat as not running
        logger.exception("Could not check run %s status", run_id)
        return False


async def _best_effort_fail(run_id: UUID, exc: Exception) -> None:
    """Best-effort: mark a run FAILED from a fresh, isolated session."""

    from sqlmodel import Session as SQLSession

    from app.database.session import engine

    try:
        with SQLSession(engine) as s:
            run_row = s.get(WorkflowRun, run_id)
            if run_row is None or run_row.status != WorkflowRunStatus.RUNNING:
                return
            finalize_workflow_run(
                s,
                run_row,
                status=WorkflowRunStatus.FAILED,
                error_message=f"{type(exc).__name__}: {exc}",
            )
    except Exception:  # noqa: BLE001 - nothing left to do
        logger.exception(
            "Could not finalize workflow run %s as FAILED", run_id
        )
