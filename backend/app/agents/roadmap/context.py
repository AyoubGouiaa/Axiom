"""Roadmap Agent input context.

Typed boundary between the upstream agents (Knowledge, Dataset, Architecture)
and the Roadmap Agent. This model is the only way context reaches the agent —
keeping the boundary explicit makes future LangGraph integration
straightforward: extract/build a ``RoadmapContext`` from graph state, pass it
to ``RoadmapAgent.run()``.

The Architecture Agent produces multiple candidates but selects exactly one.
Only that ``selected_architecture`` crosses this boundary — the candidate list
never reaches the Roadmap Agent, so the roadmap is built from one frozen
architecture.
"""

from pydantic import BaseModel

from app.schemas.architecture import ArchitectureCandidate
from app.schemas.dataset import DatasetResult
from app.schemas.research import ResearchResult


class RoadmapContext(BaseModel):
    """All information the Roadmap Agent needs to build the implementation roadmap.

    ``idea`` is always required. The upstream results are optional so the agent
    can also be exercised in isolation during development or testing, but a
    real invocation should supply them all.

    ``selected_architecture`` is the single best architecture chosen by the
    Architecture Agent; the roadmap is built from it exclusively.
    """

    idea: str
    knowledge_result: ResearchResult | None = None
    dataset_result: DatasetResult | None = None
    selected_architecture: ArchitectureCandidate | None = None
