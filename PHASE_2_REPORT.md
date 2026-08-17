# Phase 2 — Structured Multi-Agent Output Contracts

Status: **PHASE 2 — COMPLETE (YES)**

## 1. Files created

- `backend/app/schemas/research.py` — `ResearchResult` (nested `ResearchPaper`), `SourceType` enum.
- `backend/app/schemas/dataset.py` — `DatasetResult` (nested `DatasetEntry`).
- `backend/app/schemas/diagram.py` — `DiagramResult` (nested `DiagramComponent` / `DiagramRelationship`), `DiagramType`, `RelationshipType` enums.
- `backend/app/schemas/roadmap.py` — `RoadmapResult` (nested `RoadmapPhase` / `RoadmapTask`), `Complexity` enum.
- `backend/app/schemas/architecture.py` — `ArchitectureResult` (nested `ArchitectureComponent` / `ArchitectureDecision`).
- `PHASE_2_REPORT.md` — this report.

## 2. Files modified

- `backend/app/schemas/__init__.py` — exports all five results + nested types.
- `backend/app/services/llm/base.py` — `complete_structured(messages, response_model)` added to `LLMClient` Protocol (Phase 2, prior step).
- `backend/app/services/llm/openrouter.py` — provider implements `complete_structured` via SDK `parse()`; remains fully generic (no per-agent branches).
- `backend/app/services/llm/__init__.py` — docstring only.

## 3. What each contract represents

| Contract | Agent | Shape |
|---|---|---|
| `ResearchResult` | Research Papers | `papers[]` — title, authors, publication_date, publisher, url, source_type, summary, context, problem, findings[], relevance |
| `DatasetResult` | Dataset | `datasets[]` — name, provider, url, description, use_case, domain, size, format, license, characteristics[], relevance, access_info |
| `DiagramResult` | Diagram | diagram_type, purpose, `components[]` (id, name, kind, attributes[], description), `relationships[]` (source, target, type, label) |
| `RoadmapResult` | Roadmap | overview, `phases[]` — name, description, milestones[], `tasks[]` (name, description, dependencies[], recommended_order, complexity, estimated_effort, technologies[], risks[]), complexity, estimated_effort |
| `ArchitectureResult` | Architecture | architecture_style, overview, `components[]` (name, layer, responsibility, technologies[], communicates_with[]), data_flow[], `decisions[]` (decision, rationale, tradeoffs[]) |

Each contract is deliberately distinct and scoped to its agent's responsibility. No shared mega-schema.

## 4. How the LLM receives and follows the schema

The caller passes the Pydantic class as `response_model`. `OpenRouterLLMClient.complete_structured` calls `client.chat.completions.parse(response_format=response_model)`. The SDK converts the Pydantic schema into a strict JSON schema and sends it to the model via `response_format={"type": "json_schema", ...}`. The model therefore receives two instructions simultaneously: the system/user prompt (what to do) and the JSON schema (exactly how to structure output). No prompt-only JSON instructions are relied upon.

## 5. How Pydantic validation works

The SDK's `parse()` runs the reply through `model_validate_json` against the schema. The provider checks `message.parsed is None` and raises `LLMError` when parsing/validation fails (SDK `OpenAIError`, `pydantic.ValidationError`, empty/unparseable output → `LLMError`). The returned object is always a validated Pydantic instance — never a raw dict. Non-Pydantic `response_model` is rejected (`TypeError`).

Strict-mode compatibility: fields that may be omitted are nullable (`str | None = None`); strict `required`-all semantics are preserved.

## 6. Real model/provider used

- Provider: OpenRouter (`https://openrouter.ai/api/v1`)
- Model: `qwen/qwen3-32b`
- Real API key from `backend/.env`. No mocks.

## 7. Tests executed and results (each = real LLM call)

| Agent | Call | Result |
|---|---|---|
| Research Papers | `complete_structured(messages, ResearchResult)` | PASS — validated `ResearchResult`, 3333 bytes JSON |
| Dataset | `complete_structured(messages, DatasetResult)` | PASS — validated `DatasetResult`, 2474 bytes |
| Diagram | `complete_structured(messages, DiagramResult)` | PASS — validated `DiagramResult`, 1637 bytes |
| Roadmap | `complete_structured(messages, RoadmapResult)` | PASS — validated `RoadmapResult`, 4060 bytes |
| Architecture | `complete_structured(messages, ArchitectureResult)` | PASS — validated `ArchitectureResult`, 4241 bytes |
| Nested spot-checks | DiagramResult/ArchitectureResult repeated calls | PASS — nested lists populated (components + relationships / components + decisions) |
| `complete()` | free-text | PASS — returns `str` ("pong") |
| `/api/v1/llm/ping` unauthenticated | TestClient | PASS — 401 |
| `/api/v1/llm/ping` authenticated | TestClient (dependency override) | PASS — 200, model `qwen/qwen3-32b` |
| Invalid `response_model` (int) | `complete_structured` | PASS — rejected with `TypeError`, no silent raw dict |

Note: strict-mode calls are slow (~2 min each) — 5 contracts + spot-checks ran ~15 min total. This is provider/model latency, not a defect.

## 8. Limitations / issues

- Strict JSON schemas force every declared field to be emitted by the model; optional info uses nullable fields (`null` → `None`), not omitted keys.
- Slow latency per strict call on qwen/qwen3-32b (~2 min); no caching/retries (out of scope).
- Enums constrain vocabulary (e.g. source_type); a value outside the enum fails validation by design.

## 9. Intentionally NOT implemented (Phase 3)

No agents, LangGraph nodes, orchestration, workflow, router/endpoints, streaming, WebSockets, tool/search APIs, retry frameworks, DB models/migrations, frontend AI changes, or new dependencies. The provider layer remains generic — it knows only "here is a Pydantic schema, return validated data matching it".

## 10. Verification of non-changes

- `git status`: only schemas + LLM service + report changed. No frontend files, no DB/migrations, no alembic changes.
- `requirements.txt`: only pre-existing `openai==3.1.0` from Phase 1; no new dependencies added for Phase 2.

---

# Phase 2 Gate

"Is AXIOM Phase 2 100% complete?"

**YES**

- [x] Five agent-specific Pydantic contracts exist.
- [x] ResearchResult exists and is realistic/rich but not over-engineered.
- [x] DatasetResult exists and is realistic/rich but not over-engineered.
- [x] DiagramResult exists and is realistic/rich but not over-engineered.
- [x] RoadmapResult exists and is realistic/rich but not over-engineered.
- [x] ArchitectureResult exists and is realistic/rich but not over-engineered.
- [x] Each contract is different according to its agent responsibility.
- [x] The LLM receives the selected schema through the structured-output mechanism.
- [x] Real OpenRouter qwen/qwen3-32b calls successfully produce all five outputs.
- [x] Every output is parsed into its corresponding Pydantic model.
- [x] Pydantic validation succeeds for all five real responses.
- [x] Invalid structured output cannot silently pass as a raw dict.
- [x] complete() still works.
- [x] /api/v1/llm/ping authentication still works.
- [x] No forbidden architecture changes were introduced.
- [x] No unnecessary dependencies were added.
- [x] A final verification report documents exactly what was changed and tested.
