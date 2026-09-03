"""Architecture Agent input context.

Typed boundary between upstream agents (Knowledge, Dataset) and the
Architecture Agent.  This model is the only way context reaches the
agent — keeping the boundary explicit makes future LangGraph integration
straightforward: extract/build an ``ArchitectureContext`` from graph state,
pass it to ``ArchitectureAgent.run()``.
"""

from pydantic import BaseModel

from app.schemas.dataset import DatasetResult
from app.schemas.research import ResearchResult


class ArchitectureContext(BaseModel):
    """All information the Architecture Agent needs to reason about a project.

    ``idea`` is always required.  ``knowledge_result`` and ``dataset_result``
    are optional so the agent can also be called in isolation during early
    development or testing.
    """

    idea: str
    knowledge_result: ResearchResult | None = None
    dataset_result: DatasetResult | None = None
