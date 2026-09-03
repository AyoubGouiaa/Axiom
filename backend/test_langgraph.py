"""
Standalone Script to Test AXIOM LangGraph Workflow

Purpose:
    Observes and times the real compiled LangGraph workflow execution.
    Does NOT recreate orchestration; purely invokes `graph.astream_events` 
    to drive a live terminal UI.
"""

from __future__ import annotations

import asyncio
import sys
import time
from typing import Any

from app.agents.orchestrator.graph import NODE_NAMES
from app.agents.orchestrator.run import get_graph


IDEA = (
    "A web app that helps university students find, evaluate, and match "
    "open datasets and research papers for their final-year projects."
)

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

def enable_windows_ansi() -> None:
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


# ---------------------------------------------------------------------------
# Result inspection
# ---------------------------------------------------------------------------

def compact(value: Any, max_chars: int = 150) -> str:
    if value is None:
        return "N/A"
    text = str(value).replace("\n", " ").strip()
    if len(text) > max_chars:
        return text[:max_chars] + "..."
    return text

def print_result_summary(state: dict):
    header("LANGGRAPH FINAL STATE SUMMARY")
    
    # -----------------------------------------------------------------------
    # KNOWLEDGE
    # -----------------------------------------------------------------------
    kr = state.get("knowledge_result")
    print(f"{BOLD}{MAGENTA}┌─ KNOWLEDGE RESULT{RESET}")
    if kr:
        papers = getattr(kr, "papers", [])
        print(f"│ {BOLD}Total Papers:{RESET} {len(papers)}")
        for i, p in enumerate(papers, 1):
            print("│")
            print(f"│ {BOLD}Paper {i}:{RESET} {getattr(p, 'title', 'Untitled')}")
            authors = getattr(p, 'authors', [])
            print(f"│   Authors:      {', '.join(authors) if authors else 'N/A'}")
            print(f"│   Date:         {getattr(p, 'publication_date', 'N/A')}")
            print(f"│   Source:       {getattr(p, 'publisher', 'N/A')} [{getattr(p, 'source_type', 'N/A')}]")
            print(f"│   URL:          {getattr(p, 'url', 'N/A')}")
            print(f"│   Summary:      {compact(getattr(p, 'summary', ''))}")
            print(f"│   Context:      {compact(getattr(p, 'context', ''))}")
            print(f"│   Problem:      {compact(getattr(p, 'problem', ''))}")
            findings = getattr(p, 'findings', [])
            print(f"│   Findings:     {len(findings)} points")
            for f in findings:
                print(f"│      - {compact(f, 120)}")
            print(f"│   Relevance:    {compact(getattr(p, 'relevance', ''))}")
    else:
        print("│ No result")
    print(f"{MAGENTA}└{'─' * 77}{RESET}")
    print()

    # -----------------------------------------------------------------------
    # DATASET
    # -----------------------------------------------------------------------
    dr = state.get("dataset_result")
    print(f"{BOLD}{MAGENTA}┌─ DATASET RESULT{RESET}")
    if dr:
        datasets = getattr(dr, "datasets", [])
        print(f"│ {BOLD}Total Datasets:{RESET} {len(datasets)}")
        for i, d in enumerate(datasets, 1):
            print("│")
            print(f"│ {BOLD}Dataset {i}:{RESET} {getattr(d, 'name', 'Unnamed')}")
            print(f"│   Provider:     {getattr(d, 'provider', 'N/A')}")
            print(f"│   Domain:       {getattr(d, 'domain', 'N/A')} | Format: {getattr(d, 'format', 'N/A')} | Size: {getattr(d, 'size', 'N/A')}")
            print(f"│   License:      {getattr(d, 'license', 'N/A')}")
            print(f"│   URL:          {getattr(d, 'url', 'N/A')}")
            print(f"│   Description:  {compact(getattr(d, 'description', ''))}")
            print(f"│   Use Case:     {compact(getattr(d, 'use_case', ''))}")
            print(f"│   Relevance:    {compact(getattr(d, 'relevance', ''))}")
            print(f"│   Access Info:  {compact(getattr(d, 'access_info', ''))}")
            chars = getattr(d, 'characteristics', [])
            if chars:
                print(f"│   Characteristics: {len(chars)}")
                for char in chars:
                    print(f"│      - {compact(char, 120)}")
    else:
        print("│ No result")
    print(f"{MAGENTA}└{'─' * 77}{RESET}")
    print()

    # -----------------------------------------------------------------------
    # ARCHITECTURE
    # -----------------------------------------------------------------------
    ar = state.get("architecture_result")
    sa = state.get("selected_architecture")
    print(f"{BOLD}{MAGENTA}┌─ ARCHITECTURE RESULT{RESET}")
    if ar:
        candidates = getattr(ar, "candidates", [])
        print(f"│ {BOLD}Total Candidates:{RESET} {len(candidates)}")
        print("│")
        
        for i, c in enumerate(candidates, 1):
            is_selected = sa and (getattr(c, 'overview', '') == getattr(sa, 'overview', ''))
            sel_mark = f"{GREEN}★ (SELECTED){RESET}" if is_selected else ""
            print(f"│ {BOLD}Candidate {i}:{RESET} [{getattr(c, 'style', 'N/A')}] {sel_mark}")
            print(f"│   Overview: {compact(getattr(c, 'overview', ''))}")
            
            comps = getattr(c, 'components', [])
            print(f"│   Components ({len(comps)}):")
            for comp in comps:
                cname = getattr(comp, 'name', '')
                clayer = getattr(comp, 'layer', '')
                ctech = getattr(comp, 'technologies', [])
                print(f"│      - {cname} ({clayer}): {', '.join(ctech) if ctech else 'N/A'}")
            
            flows = getattr(c, 'data_flow', [])
            print(f"│   Data Flow ({len(flows)} steps):")
            for flow in flows:
                print(f"│      - {compact(flow, 120)}")
                
            decs = getattr(c, 'decisions', [])
            if decs:
                print(f"│   Decisions ({len(decs)}):")
                for dec in decs:
                    print(f"│      - {compact(getattr(dec, 'decision', ''), 100)}")
            print("│")
            
        print(f"│ {BOLD}Selection Reason:{RESET} {compact(getattr(ar, 'selection_reason', ''))}")
    else:
        print("│ No result")
    print(f"{MAGENTA}└{'─' * 77}{RESET}")
    print()

    # -----------------------------------------------------------------------
    # ROADMAP
    # -----------------------------------------------------------------------
    rm = state.get("roadmap_result")
    print(f"{BOLD}{MAGENTA}┌─ ROADMAP RESULT{RESET}")
    if rm:
        print(f"│ {BOLD}Project Goal:{RESET} {compact(getattr(rm, 'project_goal', ''))}")
        print(f"│ {BOLD}Overview:{RESET} {compact(getattr(rm, 'overview', ''))}")
        
        phases = getattr(rm, "phases", [])
        print(f"│ {BOLD}Total Phases:{RESET} {len(phases)}")
        for p in phases:
            print("│")
            print(f"│ {BOLD}Phase {getattr(p, 'phase_number', '?')}:{RESET} {getattr(p, 'title', 'Untitled')}")
            print(f"│   Description:   {compact(getattr(p, 'description', ''))}")
            print(f"│   Goal:          {compact(getattr(p, 'goal', ''))}")
            print(f"│   Reason:        {compact(getattr(p, 'reason', ''))}")
            prereqs = getattr(p, 'prerequisites', [])
            if prereqs:
                print(f"│   Prerequisites: {', '.join(prereqs)}")
            print(f"│   Completion:    {compact(getattr(p, 'completion_criteria', ''))}")
            
            steps = getattr(p, 'steps', [])
            print(f"│   Steps ({len(steps)}):")
            for s in steps:
                stitle = getattr(s, 'title', '')
                tasks = getattr(s, 'tasks', [])
                print(f"│      {getattr(s, 'step_number', '?')}. {stitle}")
                if tasks:
                    print(f"│         Tasks: {len(tasks)} items")
    else:
        print("│ No result")
    print(f"{MAGENTA}└{'─' * 77}{RESET}")
    print()

    # -----------------------------------------------------------------------
    # SYSTEM DESIGN
    # -----------------------------------------------------------------------
    sd = state.get("system_design_result")
    print(f"{BOLD}{MAGENTA}┌─ SYSTEM DESIGN RESULT{RESET}")
    if sd:
        diag_type = getattr(sd, "diagram_type", "unknown")
        print(f"│ {BOLD}Diagram Type:{RESET} {diag_type}")
        print(f"│ {BOLD}Explanation:{RESET} {compact(getattr(sd, 'explanation', ''))}")
        
        mermaid = getattr(sd, "mermaid_code", getattr(sd, "mermaid", ""))
        print("│")
        print(f"│ {BOLD}Mermaid Code:{RESET}")
        print("│ ```mermaid")
        for line in mermaid.splitlines():
            print(f"│ {line}")
        print("│ ```")
    else:
        print("│ No result")
    print(f"{MAGENTA}└{'─' * 77}{RESET}")


# ---------------------------------------------------------------------------
# UI Loop & Execution
# ---------------------------------------------------------------------------

class WorkflowUI:
    def __init__(self):
        self.node_status = {name: "WAITING" for name in NODE_NAMES}
        self.node_starts = {name: 0.0 for name in NODE_NAMES}
        self.node_ends = {name: 0.0 for name in NODE_NAMES}
        self.global_start = time.perf_counter()
        self.stop_ui = asyncio.Event()
        self.lines_to_draw = 7  # Accurate count of lines drawn in draw_loop

    def format_node(self, name: str, display_name: str) -> str:
        status = self.node_status.get(name, "WAITING")
        now = time.perf_counter()
        
        if status == "WAITING":
            color = DIM
            icon = " "
            timer = ""
        elif status == "RUNNING":
            color = YELLOW
            icon = "⏳"
            elapsed_time = now - self.node_starts[name]
            timer = f" [{elapsed(elapsed_time)}]"
        elif status == "COMPLETE":
            color = GREEN
            icon = "✓"
            elapsed_time = self.node_ends[name] - self.node_starts[name]
            timer = f" [{elapsed(elapsed_time)}]"
        else:
            color = RED
            icon = "✗"
            timer = ""

        return f"{color}{icon} {display_name:<18} : {status:<8}{timer}{RESET}"

    async def draw_loop(self):
        # Print initial blank lines to reserve space
        print("\n" * self.lines_to_draw)
        
        while not self.stop_ui.is_set():
            now = time.perf_counter()
            global_el = now - self.global_start
            
            # Move cursor up exactly `lines_to_draw` lines
            sys.stdout.write(f"\033[{self.lines_to_draw}F")
            
            # Draw exactly `lines_to_draw` lines, clearing each line before writing
            sys.stdout.write(f"\033[K{BOLD}{CYAN}Global Time:{RESET} {elapsed(global_el)}\n")
            sys.stdout.write(f"\033[K{BOLD}--- Parallel Phase ---{RESET}\n")
            
            k_line = self.format_node("knowledge_node", "Knowledge Agent")
            d_line = self.format_node("dataset_node", "Dataset Agent")
            sys.stdout.write(f"\033[K{k_line}  |  {d_line}\n")
            
            sys.stdout.write(f"\033[K{BOLD}--- Sequential Phase ---{RESET}\n")
            sys.stdout.write(f"\033[K{self.format_node('architecture_node', 'Architecture Agent')}\n")
            sys.stdout.write(f"\033[K{self.format_node('roadmap_node', 'Roadmap Agent')}\n")
            sys.stdout.write(f"\033[K{self.format_node('system_design_node', 'System Design')}\n")
            sys.stdout.flush()
            
            await asyncio.sleep(0.1)


async def run_test():
    enable_windows_ansi()
    header("LANGGRAPH WORKFLOW TEST")
    print(f"{BOLD}Idea:{RESET} {IDEA}\n")
    
    ui = WorkflowUI()
    ui_task = asyncio.create_task(ui.draw_loop())
    
    graph = get_graph()
    
    final_state = None
    try:
        # LangGraph nodes are runnables. We can use astream_events.
        # The final output is in the 'on_chain_end' event where the run_id matches the root.
        
        root_run_id = None
        async for event in graph.astream_events({"idea": IDEA}, version="v2"):
            kind = event["event"]
            name = event["name"]
            
            if kind == "on_chain_start" and root_run_id is None and not name in NODE_NAMES:
                root_run_id = event["run_id"]
                
            if name in NODE_NAMES:
                if kind == "on_chain_start":
                    ui.node_status[name] = "RUNNING"
                    ui.node_starts[name] = time.perf_counter()
                elif kind == "on_chain_end":
                    ui.node_status[name] = "COMPLETE"
                    ui.node_ends[name] = time.perf_counter()
            
            if kind == "on_chain_end" and event.get("run_id") == root_run_id:
                final_state = event.get("data", {}).get("output")
                
    except Exception as e:
        ui.stop_ui.set()
        await ui_task
        print(f"\n{RED}ERROR: {e}{RESET}")
        import traceback
        traceback.print_exc()
        return

    ui.stop_ui.set()
    await ui_task
    
    # Ensure final output is cleared and redraw one last time accurately
    sys.stdout.write(f"\033[{ui.lines_to_draw}F")
    sys.stdout.write(f"\033[K{BOLD}{CYAN}Global Time:{RESET} {elapsed(time.perf_counter() - ui.global_start)}\n")
    sys.stdout.write(f"\033[K{BOLD}--- Parallel Phase ---{RESET}\n")
    sys.stdout.write(f"\033[K{ui.format_node('knowledge_node', 'Knowledge Agent')}  |  {ui.format_node('dataset_node', 'Dataset Agent')}\n")
    sys.stdout.write(f"\033[K{BOLD}--- Sequential Phase ---{RESET}\n")
    sys.stdout.write(f"\033[K{ui.format_node('architecture_node', 'Architecture Agent')}\n")
    sys.stdout.write(f"\033[K{ui.format_node('roadmap_node', 'Roadmap Agent')}\n")
    sys.stdout.write(f"\033[K{ui.format_node('system_design_node', 'System Design')}\n")
    sys.stdout.flush()
    
    global_total = time.perf_counter() - ui.global_start
    print(f"\n{BOLD}{GREEN}✓ LANGGRAPH WORKFLOW COMPLETE in {elapsed(global_total)}{RESET}\n")
    
    if final_state:
        print_result_summary(final_state)
    else:
        print(f"{RED}Failed to capture final graph state.{RESET}")

if __name__ == "__main__":
    try:
        asyncio.run(run_test())
    except KeyboardInterrupt:
        print(f"\n{YELLOW}Interrupted by user.{RESET}")
        sys.exit(130)

