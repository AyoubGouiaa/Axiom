"""System Design Agent input context.

Typed boundary between the upstream agents (Knowledge, Dataset, Architecture,
Roadmap) and the System Design Agent. This model is the only way context
reaches the agent — keeping the boundary explicit makes future LangGraph
integration straightforward: extract/build a ``SystemDesignContext`` from graph
state, pass it to ``SystemDesignAgent.run()``.

The selected architecture is authoritative for architectural technologies and
components; the roadmap is authoritative for the implementation scope. Only the
single ``selected_architecture`` crosses this boundary (never the candidate
list), preserving the Architecture -> downstream isolation.
"""

from pydantic import BaseModel

from app.schemas.architecture import ArchitectureCandidate
from app.schemas.dataset import DatasetResult
from app.schemas.research import ResearchResult
from app.schemas.roadmap_detail import RoadmapResult


class SystemDesignContext(BaseModel):
    """All information the System Design Agent needs to produce a class diagram.

    ``idea`` is always required. The upstream results are optional so the agent
    can also be exercised in isolation during development or testing, but a
    real invocation should supply them all.

    ``selected_architecture`` is the single best architecture chosen by the
    Architecture Agent; the class diagram is derived from it exclusively.
    ``roadmap_result`` is the Roadmap Agent's implementation roadmap, which
    defines the implementation scope the classes must cover.
    """

    idea: str
    knowledge_result: ResearchResult | None = None
    dataset_result: DatasetResult | None = None
    selected_architecture: ArchitectureCandidate | None = None
    roadmap_result: RoadmapResult | None = None
