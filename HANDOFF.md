# AXIOM — CONVERSATION HANDOFF / CONTEXT MIGRATION

> This file is the single source of truth for continuing work in a NEW conversation.
> We are moving to **PHASE ZERO** (LangGraph orchestration) on a clean context.
> Read the entire repo's `AGENTS.md` and `PROJECT_SPEC.md` first — they are authoritative.

---

## 1. WHAT AXIOM IS

AXIOM is a Next.js + FastAPI application that transforms a **project idea** into a complete
development plan through **five coordinated AI agents** (each produces a structured Pydantic
artifact). Later, an **Orchestrator (LangGraph)** will run them in sequence and stream events
to the frontend over WebSockets.

Pipeline (per PROJECT_SPEC, "Agent 5 Orchestrator" built with LangGraph):

```
IDEA → Knowledge → Dataset → Architecture → Roadmap → System Design  (→ ML prediction)
```

Final planned outputs: research papers, datasets, selected architecture, implementation
roadmap, and a Mermaid class diagram — rendered by the frontend as cards + Mermaid diagrams.

---

## 2. REPOSITORY LAYOUT

- `frontend/` — Next.js 16.3.0 + React 19 + TypeScript + Tailwind v4. Only auth + projects today.
- `backend/` — FastAPI + Python 3.11.9 venv at `backend/.venv`.
- `PROJECT_SPEC.md` — **frozen** design doc (agent workflow, events, LLM stack LangChain, LangGraph
  orchestration, WebSockets, UI design frozen). Read before building.
- `AGENTS.md` — repo rules + gotchas (root).

### Backend structure (pre-created for the plan)
```
app/
  agents/        knowledge/ dataset/ architecture/ roadmap/ system_design/
  api/routes/    auth.py  projects.py  llm.py
  core/          config.py  security.py
  database/      session.py
  models/        user/ project/ artifact/ workflow_run/
  schemas/       (*Result contracts, per-agent + artifact/workflow_run/llm/diagram)
  services/
    llm/         base.py (LLMClient Protocol)  openrouter.py (OpenRouterLLMClient)
    search/      base.py service.py providers/{crossref,semantic_scholar}
    dataset/     base.py service.py providers/{huggingface}
    architecture/ base.py service.py providers/{github}
  main.py
```

---

## 3. THE FIVE AGENTS — CURRENT STATE (ALL DONE)

All five agents are **implemented and live-verified**. Each is a standalone class with a
`run(...)` async method returning a typed Pydantic `*Result`. Each constructs its own LLM
**inline** from `settings.openrouter_*`:

```python
ChatOpenAI(model=settings.openrouter_model,
           api_key=settings.openrouter_api_key,
           base_url=settings.openrouter_base_url,
           temperature=0.2,
           max_tokens=8192)          # Agent-specific structured output + optional bind_tools
```

| Agent | Input (context) | Output schema | Tools | Notes |
|-------|-----------------|--------------|-------|-------|
| **Knowledge** | `idea` (str) | `ResearchResult` (`research.py`) | `search_papers` | tool loop, papers list |
| **Dataset** | `idea` (str) | `DatasetResult` (`dataset.py`) | `search_datasets` | tool loop (added logging), datasets list |
| **Architecture** | `ArchitectureContext` (idea+knowledge+dataset) | `ArchitectureResult` (`architecture.py`) | `search_architecture` | candidates + exactly one `selected_architecture` |
| **Roadmap** | `RoadmapContext` (idea+knowledge+dataset+**selected** arch) | `RoadmapResult` (`roadmap_detail.py`) | none | min 3 phases, corrective retry, consistency guard |
| **System Design** | `SystemDesignContext` (above + roadmap) | `SystemDesignResult` (`system_design.py`) | none | Mermaid `classDiagram`, diagram_type locked `"class"` |

Key design features implemented:
- Agents **never return Markdown**; always structured JSON (Pydantic).
- Provider isolation: agents only read `settings.openrouter_*` — no hardcoded URLs/models.
- `max_tokens=8192` on all 5 (literal in Knowledge/Dataset/Architecture; `MAX_TOKENS` const in
  Roadmap/System Design).
- Roadmap has a **consistency guard** (`app/agents/roadmap/consistency.py`) — deterministic,
  no-LLM — enforcing: single frontend framework, exact class count from the idea, no geospatial
  (PostGIS) unless in arch. Wired into `run()`.
- System Design normalizes Mermaid (strips fences) and **never invents technologies** (arch-authoritative).

### Live verification
- Knowledge + Dataset + Architecture + Roadmap + System Design pipeline verified end-to-end.
- System Design isolated live test: 6 classes (User, Image, Prediction, Model, Dataset,
  ModelService), valid Mermaid with cardinalities, diagram_type=class, no invented tech.

---

## 4. TESTS (EXISTING, ALL DETERMINISTIC SUITE PASSES)

- `test_architecture_roadmap_boundary.py` — 9 deterministic (no-LLM) tests: arch selection,
  roadmap isolation (no tech leak), arch completeness, viability, retry, frontend-framework
  consistency, class-count preservation, PostGIS stripping. **PASS (9).**
- `test_system_design.py` — 5 deterministic tests: schema contract (class-only), boundary
  no-leak, Mermaid fence normalization, context completeness, literal round-trip. **PASS (5).**
- `test_agent.py` — live Dataset smoke (needs credits; run manually).
- `test_langchain.py` — live ChatOpenAI smoke (needs credits).
- `test_architecture_integration.py`, `test_roadmap_integration.py`, `test_system_design_integration.py`,
  `test_system_design_live.py` — **live/LLM** tests (need credits; run manually).
- Deterministic run cmd (from `backend/`):
  `$env:PYTHONPATH=...; $env:PYTHONIOENCODING='utf-8'; & .venv\Scripts\python.exe -m unittest test_architecture_roadmap_boundary test_system_design` → `Ran 14 tests ... OK`
- No CI configured. Commands (from AGENTS.md):
  - Frontend: `npm run dev`, `npm run lint`, `npm run build` (in `frontend/`)
  - Backend: `& .venv\Scripts\python -m uvicorn app.main:app --reload` (in `backend/`)

---

## 5. GOTCHAS / IMPORTANT FACTS

1. **`backend/requirements.txt` is OUT OF SYNC.** It lists `openai` but **NOT**
   `langchain`, `langchain-core`, `langchain-openai`, `langgraph` — yet `.venv` HAS them
   installed (langchain 1.3.15, langchain-core 1.5.5, langchain-openai 1.5.1,
   langchain-protocol 0.0.18, langgraph 1.2.11, langchain-checkpoint, prebuilt, sdk, langsmith,
   openai 3.1.0, tenacity 9.1.4, httpx 0.28.1). The agents require the langchain packages.
   → **Before Phase Zero, add the langchain/langgraph deps to `requirements.txt`** (they're
   installed, just not listed). Fresh-env builds would break without them.
2. `frontend/AGENTS.md` and `frontend/CLAUDE.md` are auto-generated by `next dev`
   (via `node_modules/next/dist/server/lib/generate-agent-files.js`). Do NOT delete/edit;
   commit them as-is.
3. Next.js is **v16** — newer than most training data. Read bundled docs at
   `frontend/node_modules/next/dist/docs/` before writing Next/React code.
4. `@/*` imports map to `frontend/src/*`.
5. Run python as `& .venv\Scripts\python ...` from `backend\`. Online code needs
   `$env:PYTHONPATH='...\backend'` if the script runs from a temp dir.
6. LLM: OpenRouter `qwen/qwen3-32b` via `ChatOpenAI`. langchain-openai 1.5.1 converts
   `max_tokens` → `max_completion_tokens` on the wire (verified via `_get_request_payload`).
7. Online verification consumes OpenRouter credits. **Do not run live tests unnecessarily.**

---

## 6. GIT STATE

Last commits (`main`):
```
884d14d Developed Knowledge Agent & Dataset Agent     (HEAD)
c590e39 fixing Project creation and history
33e0f85 Built Adding projects logic
d968ec4 Built Authentication Backend + frontend
1f358c6 Added Landing Page and setting up overall theme
98393d4 fixing github problems
528596a First commit
```

Uncommitted work (expected, do NOT lose):
- Modified: `.env.example`, `agents/dataset/agent.py` (logging), `agents/dataset/prompt.py`,
  `agents/knowledge/agent.py` (max_tokens), `core/config.py` (added `github_api_token`),
  `schemas/__init__.py` (exports), `schemas/architecture.py`, `services/dataset/*`, `test_agent.py`.
- Untracked (new): `agents/architecture/`, `agents/roadmap/`, `agents/system_design/`,
  `schemas/roadmap_detail.py`, `schemas/system_design.py`, `services/architecture/`,
  `test_architecture_integration.py`, `test_architecture_roadmap_boundary.py`,
  `test_roadmap_integration.py`, `test_system_design.py`, `test_system_design_integration.py`,
  `test_system_design_live.py`.

Note: the `max_tokens=8192` fix to Knowledge/Dataset/Architecture (the OpenRouter 402 fix) is
**uncommitted** (shows as `M agents/knowledge/agent.py`), as are the architecture/roadmap/
system_design agents. **These are the current working changes — do not blow them away.**

---

## 7. WHAT IS DONE (COMPLETED PHASES / MILESTONES)

- **Phase: Foundation** — Auth (Supabase), projects CRUD, landing page, theme, venv, config.
- **Knowledge Agent** — done, live-verified.
- **Dataset Agent** — done, live-verified (with detailed logging added).
- **Architecture Agent** — done (candidates + one selection).
- **Roadmap Agent** — done, with consistency guard + collapse retry (MIN_PHASES=3, MAX_TOKENS=8192).
- **System Design Agent** — done (Mermaid class diagram only).
- **OpenRouter 402 (unbounded token) fix** — root cause diagnosed; `max_tokens=8192` added to
  Knowledge/Dataset/Architecture (Roadmap/System Design already had it). Live deferral: full
  pipeline re-run deferred to your manual run (credits). Deterministic 14 tests pass.
- **Read-only LLM Provider Switchability Audit** — completed. Verdict: **SAFE WITH CONDITIONS**
  to switch provider/model now; config-centralized; frontend decoupled; LangGraph **READY WITH
  MINOR PREPARATION**.

---

## 8. WHERE WE ARE NOW (PHASE ZERO START)

We are about to begin **PHASE ZERO: LangGraph Orchestration**. This is the "Agent 5 —
Orchestrator" milestone from PROJECT_SPEC:
- Build a LangGraph graph that runs the 5 agents in order.
- Collect each agent's output (the `*Result` Pydantic objects).
- Produce a final combined response.
- (PROJECT_SPEC also lists: agents start, control order, collect outputs, final response; later
  event/WebSocket streaming.)
- Persistence of artifacts into `WorkflowRun` / `Artifact` tables (models exist, no route writes
  them yet) and a workflow API endpoint.

### LangGraph readiness (from the audit) — agents ARE ready:
- Each agent exposes a single `run(context) -> Result` async method + typed `*Context`/`*Result`.
- Boundaries are clean: **only Pydantic objects cross agent boundaries** — no `AIMessage` /
  LangChain / OpenAI objects escape an agent (this is intentional, noted in the context
  docstrings "making future LangGraph integration straightforward").
- Provider selection is independent of orchestration (each agent reads settings internally).
- `langgraph` 1.2.11 is **already installed** in the venv (not yet used by app code).

### What Phase Zero likely needs (not yet built — to confirm with user):
1. Add `langgraph` (+ deps) to `requirements.txt`.
2. An orchestrator module (e.g. `app/orchestrator/` or `app/services/workflow/`) defining a
   LangGraph `StateGraph` with the 5 nodes, wiring idea → Knowledge → Dataset → Architecture →
   Roadmap → System Design state, storing each `*Result`.
3. A workflow API route (e.g. POST to run a pipeline for a project) + WebSocket streaming
   (per PROJECT_SPEC frozen rule: stream events, never block until workflow finishes).
4. Persist to `WorkflowRun` + `Artifact` tables (models already scaffolded).
5. Frontend to subscribe to events and render artifacts (cards + Mermaid) — this is the frozen
   UI direction.

---

## 9. FROZEN RULES TO RESPECT (from AGENTS.md / PROJECT_SPEC)

- Agents never return Markdown — always structured JSON (Pydantic). Frontend renders artifacts
  as cards + Mermaid diagrams.
- Every workflow step emits an event streamed to the frontend (WebSockets); never block until
  the whole workflow finishes.
- Exactly **one** ML model planned (complexity/duration prediction); do not add more.
- UI design frozen: white/warm-beige palette, elegant italic serif titles, Space Grotesk body,
  subtle animated dotted background, custom line-only logo (slow smooth animation, no spin/bounce).
  Avoid AI-slop.
- Orchestrator built with LangGraph; LLM framework LangChain; Pydantic validation; WebSockets
  streaming.

---

## 10. RISKS / OPEN ITEMS FOR PHASE ZERO

- `requirements.txt` missing langchain/langgraph (fix first).
- Structured output + tool calling are model/provider-specific; switching model later needs
  re-verification (audit Part 5).
- Uncommitted working changes must be preserved (see Section 6).
- Live tests need credits — run sparingly.
- The frontend project-workspace is currently **inert**; the LangGraph/WebSocket phase is what
  activates it.

---

## 11. NEXT ACTION (START OF NEW CONVERSATION)

Proposed first steps for Phase Zero (confirm with user):
1. Fix `requirements.txt` (add langchain, langchain-core, langchain-openai, langgraph).
2. Review PROJECT_SPEC Agent 5 / Orchestrator section + confirm scope (just graph + final
   response? or WebSockets + persistence too?).
3. Design the shared workflow state schema and a `StateGraph` with the 5 agent nodes.
4. Add a workflow API route; persist `WorkflowRun`/`Artifact`.
5. Add WebSocket event streaming; wire frontend to render artifacts.

(Not yet decided/implemented — open to user's preferred ordering and scope.)
