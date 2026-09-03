"""
AXIOM — Manual LangGraph-Shaped Workflow Benchmark

Purpose:
    Execute the complete five-agent AXIOM workflow using real agents/tools/LLM,
    but WITHOUT LangGraph.

Execution topology:

    START
      |
      +--------------------+
      |                    |
      v                    v
  Knowledge             Dataset
      |                    |
      +--------- WAIT -----+
                |
                v
          Architecture
                |
                v
             Roadmap
                |
                v
          System Design
                |
                v
               END

This script is measurement/benchmark infrastructure only.
It does NOT modify the production application.
"""

from __future__ import annotations

import asyncio
import json
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = PROJECT_ROOT / "backend"

if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))


IDEA = (
    "A web app that helps university students find, evaluate, and match "
    "open datasets and research papers for their final-year projects."
)


# ---------------------------------------------------------------------------
# Imports from the REAL AXIOM application
# ---------------------------------------------------------------------------

from app.agents.knowledge.agent import KnowledgeAgent
from app.agents.dataset.agent import DatasetAgent
from app.agents.architecture.agent import ArchitectureAgent
from app.agents.architecture.context import ArchitectureContext
from app.agents.roadmap.agent import RoadmapAgent
from app.agents.roadmap.context import RoadmapContext
from app.agents.system_design.agent import SystemDesignAgent
from app.agents.system_design.context import SystemDesignContext


# ---------------------------------------------------------------------------
# Terminal formatting
# ---------------------------------------------------------------------------

RESET   = "\033[0m"
BOLD    = "\033[1m"
DIM     = "\033[2m"
CYAN    = "\033[96m"
GREEN   = "\033[92m"
YELLOW  = "\033[93m"
RED     = "\033[91m"
BLUE    = "\033[94m"
MAGENTA = "\033[95m"
WHITE   = "\033[97m"


def enable_windows_ansi() -> None:
    """Best-effort ANSI support on Windows terminals."""
    if sys.platform != "win32":
        return
    try:
        import os
        os.system("")
    except Exception:
        pass


def elapsed(seconds: float) -> str:
    minutes = int(seconds // 60)
    secs = seconds % 60
    if minutes:
        return f"{minutes}m {secs:05.2f}s"
    return f"{secs:05.2f}s"


def line(char="─", width=78):
    print(char * width)


def header(title: str):
    print()
    print(f"{BOLD}{CYAN}{'═' * 78}{RESET}")
    print(f"{BOLD}{CYAN}{title.center(78)}{RESET}")
    print(f"{BOLD}{CYAN}{'═' * 78}{RESET}")


def stage_done(name: str, seconds: float):
    print(
        f"\r{GREEN}✓ {name} COMPLETE{RESET} "
        f"{BOLD}({elapsed(seconds)}){RESET}"
        + " " * 10
    )


def stage_failed(name: str, seconds: float, exc: Exception):
    print(
        f"\r{RED}✗ {name} FAILED{RESET} "
        f"{BOLD}({elapsed(seconds)}){RESET}"
        + " " * 10
    )
    print(f"{RED}{type(exc).__name__}: {exc}{RESET}")


# ---------------------------------------------------------------------------
# Live timer helpers
# ---------------------------------------------------------------------------

async def _live_timer(label: str, start: float, stop_event: asyncio.Event) -> None:
    """Prints a live updating timer (carriage-return) until stop_event is set."""
    while not stop_event.is_set():
        elapsed_now = time.perf_counter() - start
        sys.stdout.write(
            f"\r{YELLOW}⏳ {label} … {elapsed(elapsed_now)}{RESET}"
        )
        sys.stdout.flush()
        try:
            await asyncio.wait_for(
                asyncio.shield(asyncio.get_event_loop().create_future()),
                timeout=1.0,
            )
        except (asyncio.TimeoutError, asyncio.CancelledError):
            pass
        if stop_event.is_set():
            break


async def _parallel_live_timer(
    label_a: str,
    label_b: str,
    start: float,
    stop_event: asyncio.Event,
) -> None:
    """Shows two side-by-side live timers for the parallel phase."""
    while not stop_event.is_set():
        elapsed_now = time.perf_counter() - start
        sys.stdout.write(
            f"\r{YELLOW}⏳ {label_a}: {elapsed(elapsed_now)}   "
            f"{label_b}: {elapsed(elapsed_now)}{RESET}"
        )
        sys.stdout.flush()
        try:
            await asyncio.wait_for(
                asyncio.shield(asyncio.get_event_loop().create_future()),
                timeout=1.0,
            )
        except (asyncio.TimeoutError, asyncio.CancelledError):
            pass
        if stop_event.is_set():
            break


async def _global_timer(start: float, stop_event: asyncio.Event) -> None:
    """Prints the live global elapsed time until stop_event is set."""
    while not stop_event.is_set():
        elapsed_now = time.perf_counter() - start
        sys.stdout.write(
            f"\r{DIM}[Global timer: {elapsed(elapsed_now)}]{RESET}"
        )
        sys.stdout.flush()
        try:
            await asyncio.wait_for(
                asyncio.shield(asyncio.get_event_loop().create_future()),
                timeout=1.0,
            )
        except (asyncio.TimeoutError, asyncio.CancelledError):
            pass
        if stop_event.is_set():
            break


# ---------------------------------------------------------------------------
# Result inspection
# ---------------------------------------------------------------------------

def as_dict(result: Any) -> dict:
    """Convert a Pydantic model into a dictionary without changing it."""
    if hasattr(result, "model_dump"):
        return result.model_dump()
    if isinstance(result, dict):
        return result
    raise TypeError(f"Unexpected result type: {type(result).__name__}")


def compact(value: Any, max_chars: int = 220) -> str:
    text = str(value).replace("\n", " ").strip()
    if len(text) > max_chars:
        return text[:max_chars] + "..."
    return text


def print_result_summary(agent_name: str, result: Any):
    data = as_dict(result)

    print()
    print(f"{BOLD}{MAGENTA}┌─ {agent_name} RESULT{RESET}")
    line("·", 78)

    print(f"{BOLD}Pydantic type:{RESET} {type(result).__name__}")
    print(f"{BOLD}Top-level fields:{RESET} {', '.join(data.keys())}")

    # Knowledge → ResearchResult
    if "papers" in data:
        papers = data.get("papers") or []
        print(f"{BOLD}Papers:{RESET} {len(papers)}")
        for i, paper in enumerate(papers[:3], 1):
            if isinstance(paper, dict):
                title = (
                    paper.get("title")
                    or paper.get("name")
                    or "Untitled"
                )
                print(f"  {DIM}{i}.{RESET} {compact(title, 110)}")

    # Dataset → DatasetResult
    if "datasets" in data:
        datasets = data.get("datasets") or []
        print(f"{BOLD}Datasets:{RESET} {len(datasets)}")
        for i, dataset in enumerate(datasets[:3], 1):
            if isinstance(dataset, dict):
                name = (
                    dataset.get("name")
                    or dataset.get("title")
                    or "Unnamed dataset"
                )
                provider = dataset.get("provider", "?")
                print(
                    f"  {DIM}{i}.{RESET} "
                    f"{compact(name, 90)} "
                    f"{DIM}[{provider}]{RESET}"
                )

    # Architecture → ArchitectureResult
    if "candidates" in data:
        candidates = data.get("candidates") or []
        print(f"{BOLD}Architecture candidates:{RESET} {len(candidates)}")
        selected = data.get("selected_architecture")
        if selected and isinstance(selected, dict):
            style    = selected.get("style", "?")
            overview = selected.get("overview", "")
            print(f"{BOLD}Selected architecture:{RESET} [{style}] {compact(overview, 120)}")
        reason = data.get("selection_reason")
        if reason:
            print(f"{BOLD}Selection reason:{RESET} {compact(reason, 150)}")

    # Roadmap → RoadmapResult
    if "phases" in data:
        phases = data.get("phases") or []
        print(f"{BOLD}Roadmap phases:{RESET} {len(phases)}")
        for i, phase in enumerate(phases[:5], 1):
            if isinstance(phase, dict):
                name = (
                    phase.get("title")
                    or phase.get("name")
                    or f"Phase {i}"
                )
                steps = phase.get("steps") or []
                print(
                    f"  {DIM}{i}.{RESET} "
                    f"{compact(name, 80)} "
                    f"{DIM}({len(steps)} steps){RESET}"
                )

    # System Design → SystemDesignResult
    # The schema field is `mermaid_code` (not `mermaid`)
    mermaid = data.get("mermaid_code") or data.get("mermaid") or ""
    if mermaid:
        diagram_type = data.get("diagram_type", "")
        explanation  = data.get("explanation", "")
        print(f"{BOLD}Diagram type:{RESET} {diagram_type}")
        print(f"{BOLD}Mermaid code:{RESET} {len(mermaid)} characters")
        if explanation:
            print(f"{BOLD}Explanation:{RESET} {compact(explanation, 160)}")

    print(f"{MAGENTA}└{'─' * 77}{RESET}")


# ---------------------------------------------------------------------------
# Stage wrapper
# ---------------------------------------------------------------------------

@dataclass
class StageResult:
    name: str
    result: Any
    seconds: float


async def run_stage(
    name: str,
    description: str,
    coroutine,
) -> StageResult:
    """
    Run a single agent coroutine with a live elapsed timer.

    The timer updates every second while the agent is running.
    When it finishes (or fails) the final duration is printed on its own line.
    """
    print()
    print(f"{BOLD}{BLUE}▶ NODE — {name}{RESET}")
    print(f"{DIM}{description}{RESET}")

    started = time.perf_counter()
    stop_event = asyncio.Event()

    timer_task = asyncio.create_task(
        _live_timer(name, started, stop_event)
    )

    try:
        result = await coroutine
        seconds = time.perf_counter() - started
        stop_event.set()
        await timer_task
        stage_done(name, seconds)
        print_result_summary(name, result)
        return StageResult(name=name, result=result, seconds=seconds)

    except Exception as exc:
        seconds = time.perf_counter() - started
        stop_event.set()
        await timer_task
        stage_failed(name, seconds, exc)
        raise


# ---------------------------------------------------------------------------
# Parallel phase wrapper
# ---------------------------------------------------------------------------

async def run_parallel_phase(idea: str) -> tuple[StageResult, StageResult]:
    """
    Run Knowledge and Dataset agents concurrently with a live dual timer.

    After both finish, the combined timing summary is printed.
    """
    print()
    print(
        f"{BOLD}{CYAN}"
        "╔══════════════════════════════════════════════════════════════════════╗"
        f"{RESET}"
    )
    print(
        f"{BOLD}{CYAN}"
        "║           PARALLEL PHASE: KNOWLEDGE ║ DATASET                      ║"
        f"{RESET}"
    )
    print(
        f"{BOLD}{CYAN}"
        "╚══════════════════════════════════════════════════════════════════════╝"
        f"{RESET}"
    )
    print(f"{DIM}Both agents are running concurrently …{RESET}")

    parallel_start = time.perf_counter()
    stop_parallel_timer = asyncio.Event()

    k_result_box: list[StageResult] = []
    d_result_box: list[StageResult] = []

    async def _run_knowledge():
        t0 = time.perf_counter()
        result = await KnowledgeAgent().run(idea)
        k_result_box.append(
            StageResult(name="KNOWLEDGE", result=result, seconds=time.perf_counter() - t0)
        )

    async def _run_dataset():
        t0 = time.perf_counter()
        result = await DatasetAgent().run(idea)
        d_result_box.append(
            StageResult(name="DATASET", result=result, seconds=time.perf_counter() - t0)
        )

    timer_task = asyncio.create_task(
        _parallel_live_timer("Knowledge", "Dataset", parallel_start, stop_parallel_timer)
    )

    k_task = asyncio.create_task(_run_knowledge())
    d_task = asyncio.create_task(_run_dataset())

    gathered = await asyncio.gather(k_task, d_task, return_exceptions=True)

    parallel_seconds = time.perf_counter() - parallel_start
    stop_parallel_timer.set()
    await timer_task

    # Re-raise any exception
    for r in gathered:
        if isinstance(r, BaseException):
            raise r

    knowledge_result = k_result_box[0]
    dataset_result   = d_result_box[0]

    # Per-agent result display
    print(f"\r{' ' * 72}")
    stage_done("KNOWLEDGE", knowledge_result.seconds)
    print_result_summary("KNOWLEDGE", knowledge_result.result)

    stage_done("DATASET", dataset_result.seconds)
    print_result_summary("DATASET", dataset_result.result)

    # Parallel phase timing summary
    sequential_equivalent = knowledge_result.seconds + dataset_result.seconds
    saved = sequential_equivalent - parallel_seconds

    print()
    print(
        f"{GREEN}✓ PARALLEL PHASE COMPLETE{RESET} "
        f"{BOLD}({elapsed(parallel_seconds)}){RESET}"
    )
    print(f"{BOLD}  Knowledge duration:       {RESET}{elapsed(knowledge_result.seconds)}")
    print(f"{BOLD}  Dataset duration:         {RESET}{elapsed(dataset_result.seconds)}")
    print(f"{BOLD}  Parallel wall-clock:      {RESET}{elapsed(parallel_seconds)}")
    print(f"{BOLD}  Sequential equivalent:    {RESET}{elapsed(sequential_equivalent)}")
    print(f"{BOLD}{GREEN}  Time saved by parallelism:{RESET} {elapsed(saved)}")

    return knowledge_result, dataset_result


# ---------------------------------------------------------------------------
# Manual LangGraph-shaped workflow
# ---------------------------------------------------------------------------

async def run_workflow():
    global_start = time.perf_counter()

    header("AXIOM — MANUAL FIVE-AGENT WORKFLOW")

    print(f"{BOLD}Model workflow:{RESET}")
    print("Knowledge || Dataset → Architecture → Roadmap → System Design")

    print()
    print(f"{BOLD}Project idea:{RESET}")
    print(f"{IDEA}")

    print()
    print(f"{BOLD}{YELLOW}▶ STARTING WORKFLOW{RESET}")

    # Spin up the global live timer
    global_stop = asyncio.Event()
    global_timer_task = asyncio.create_task(
        _global_timer(global_start, global_stop)
    )

    # -----------------------------------------------------------------------
    # NODE 1 + NODE 2 — Knowledge || Dataset (true asyncio parallelism)
    # -----------------------------------------------------------------------

    knowledge_result, dataset_result = await run_parallel_phase(IDEA)

    # -----------------------------------------------------------------------
    # NODE 3 — Architecture
    #
    # Real signature: ArchitectureAgent.run(context: ArchitectureContext)
    # -----------------------------------------------------------------------

    header("NODE 3 — ARCHITECTURE")

    arch_context = ArchitectureContext(
        idea=IDEA,
        knowledge_result=knowledge_result.result,
        dataset_result=dataset_result.result,
    )

    architecture_result = await run_stage(
        "ARCHITECTURE",
        "Selecting and validating the system architecture",
        ArchitectureAgent().run(arch_context),
    )

    # -----------------------------------------------------------------------
    # NODE 4 — Roadmap
    #
    # Real signature: RoadmapAgent.run(context: RoadmapContext)
    # Only selected_architecture crosses the boundary (not the candidate list).
    # -----------------------------------------------------------------------

    header("NODE 4 — ROADMAP")

    roadmap_context = RoadmapContext(
        idea=IDEA,
        knowledge_result=knowledge_result.result,
        dataset_result=dataset_result.result,
        selected_architecture=architecture_result.result.selected_architecture,
    )

    roadmap_result = await run_stage(
        "ROADMAP",
        "Building the implementation roadmap from the selected architecture",
        RoadmapAgent().run(roadmap_context),
    )

    # -----------------------------------------------------------------------
    # NODE 5 — System Design
    #
    # Real signature: SystemDesignAgent.run(context: SystemDesignContext)
    # Receives idea + all upstream results.
    # -----------------------------------------------------------------------

    header("NODE 5 — SYSTEM DESIGN")

    system_design_context = SystemDesignContext(
        idea=IDEA,
        knowledge_result=knowledge_result.result,
        dataset_result=dataset_result.result,
        selected_architecture=architecture_result.result.selected_architecture,
        roadmap_result=roadmap_result.result,
    )

    system_design_result = await run_stage(
        "SYSTEM DESIGN",
        "Producing the final system design and Mermaid class diagram",
        SystemDesignAgent().run(system_design_context),
    )

    # Stop the global timer
    total_seconds = time.perf_counter() - global_start
    global_stop.set()
    await global_timer_task
    print(f"\r{' ' * 72}")

    # -----------------------------------------------------------------------
    # FINAL REPORT
    # -----------------------------------------------------------------------

    stages = [
        knowledge_result,
        dataset_result,
        architecture_result,
        roadmap_result,
        system_design_result,
    ]

    parallel_seconds      = max(knowledge_result.seconds, dataset_result.seconds)
    sequential_equivalent = knowledge_result.seconds + dataset_result.seconds
    saved                 = sequential_equivalent - parallel_seconds

    header("WORKFLOW COMPLETE — TIMING TABLE")

    print(f"{BOLD}{GREEN}✓ ALL FIVE AGENTS COMPLETED SUCCESSFULLY{RESET}")

    print()
    print(f"{BOLD}{CYAN}AGENT TIMING{RESET}")
    line()

    for stage in stages:
        percentage = (
            stage.seconds / total_seconds * 100
            if total_seconds
            else 0
        )
        label = stage.name
        if stage.name in ("KNOWLEDGE", "DATASET"):
            label += " (parallel)"
        print(
            f"{label:<26}"
            f"{elapsed(stage.seconds):>12}   "
            f"{percentage:6.1f}%"
        )

    line()

    print(f"{BOLD}Parallel K+D span:          {RESET}{elapsed(parallel_seconds)}")
    print(f"{BOLD}Sequential K+D equivalent:  {RESET}{elapsed(sequential_equivalent)}")
    print(f"{BOLD}{GREEN}K+D time saved:             {RESET}{elapsed(saved)}")

    print()
    print(f"{BOLD}{CYAN}GLOBAL WORKFLOW WALL-CLOCK: {elapsed(total_seconds)}{RESET}")

    critical_path = (
        parallel_seconds
        + architecture_result.seconds
        + roadmap_result.seconds
        + system_design_result.seconds
    )
    print(f"{BOLD}Critical-path time:         {RESET}{elapsed(critical_path)}")

    # -----------------------------------------------------------------------
    # Final result summary for all five stages
    # -----------------------------------------------------------------------

    header("FINAL RESULT SUMMARY")

    for stage in stages:
        print_result_summary(stage.name, stage.result)

    # -----------------------------------------------------------------------
    # Machine-readable summary
    # -----------------------------------------------------------------------

    summary = {
        "idea": IDEA,
        "workflow_seconds": total_seconds,
        "parallel_kd_seconds": parallel_seconds,
        "sequential_kd_equivalent_seconds": sequential_equivalent,
        "parallelism_saved_seconds": saved,
        "critical_path_seconds": critical_path,
        "agents": {
            "knowledge":     knowledge_result.seconds,
            "dataset":       dataset_result.seconds,
            "architecture":  architecture_result.seconds,
            "roadmap":       roadmap_result.seconds,
            "system_design": system_design_result.seconds,
        },
        "result_types": {
            stage.name.lower().replace(" ", "_"): type(stage.result).__name__
            for stage in stages
        },
    }

    output_path = Path(__file__).with_name("axiom_manual_workflow_last_run.json")
    output_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print()
    print(f"{DIM}Machine-readable summary written to:{RESET}")
    print(f"{DIM}{output_path}{RESET}")

    print()
    print(f"{BOLD}{GREEN}END ✓ — SUCCESS{RESET}")
    print()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    enable_windows_ansi()

    try:
        asyncio.run(run_workflow())

    except KeyboardInterrupt:
        print()
        print(f"{YELLOW}Workflow interrupted by user.{RESET}")
        sys.exit(130)

    except Exception as exc:
        print()
        print(f"{RED}{BOLD}WORKFLOW FAILED{RESET}")
        print(f"{RED}{type(exc).__name__}: {exc}{RESET}")
        sys.exit(1)