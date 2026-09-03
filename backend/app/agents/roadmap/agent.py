"""AXIOM Roadmap Agent."""

import logging
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.roadmap.consistency import normalize_roadmap
from app.agents.roadmap.context import RoadmapContext
from app.agents.roadmap.prompt import SYSTEM_PROMPT
from app.schemas.roadmap_detail import RoadmapResult
from app.services.llm import get_chat_model

logger = logging.getLogger(__name__)

# A roadmap is only usable when it spans multiple meaningful phases, each with
# at least one actionable step. Below this floor the generation is collapsed
# and retried once.
MIN_PHASES = 3

# Short corrective instruction appended on a collapsed/degenerate generation.
_CORRECTIVE_RETRY = (
    "The roadmap you just produced was incomplete: it must be a complete "
    "journey covering the ENTIRE project, split into AT LEAST 3 meaningful "
    "phases, with MULTIPLE concrete steps per phase, ordered from setup to a "
    "finished, integrated, tested system. Redo it in full. Keep using EXACTLY "
    "the selected architecture's technologies, components, and datasets; do "
    "not add, replace, or merge any technologies or architecture."
)


class RoadmapAgent:
    """Roadmap Agent: synthesizes Knowledge, Dataset, and Architecture results
    into a practical student-oriented implementation roadmap.

    This is a single reasoning / structured-output agent. It has no tools and
    never performs external research.
    """

    def __init__(self) -> None:
        self.model = get_chat_model()
        self.structured_model = self.model.with_structured_output(RoadmapResult)

    @staticmethod
    def _build_user_message(context: RoadmapContext) -> str:
        """Compose the user message from the typed context.

        Keeps context compact so the LLM can focus on reasoning rather than
        drowning in raw metadata. The full selected architecture is serialized
        (overview, style, components with technologies/responsibility/
        communications, data flow, and decisions).
        """
        parts: list[str] = [f"## Project Idea\n\n{context.idea}"]

        if context.knowledge_result is not None:
            kr = context.knowledge_result
            lines: list[str] = []
            for p in kr.papers[:5]:
                findings = "; ".join(p.findings[:2]) if p.findings else "N/A"
                lines.append(
                    f"- {p.title}: {findings} [Relevance: {p.relevance}]"
                )
            parts.append("## Research / Knowledge Context\n\n" + "\n".join(lines))

        if context.dataset_result is not None:
            dr = context.dataset_result
            lines: list[str] = []
            for ds in dr.datasets[:5]:
                lines.append(
                    f"- {ds.name} ({ds.domain}): {ds.use_case} "
                    f"[Format: {ds.format or 'unknown'}] [Relevance: {ds.relevance}]"
                )
            parts.append("## Dataset Context\n\n" + "\n".join(lines))

        if context.selected_architecture is not None:
            ar = context.selected_architecture
            lines: list[str] = [f"- Style: {ar.style}"]
            lines.append(f"- Overview: {ar.overview}")
            lines.append("  Components:")
            for c in ar.components:
                tech = ", ".join(c.technologies) if c.technologies else "n/a"
                communicates = ", ".join(c.communicates_with) if c.communicates_with else "n/a"
                lines.append(
                    f"    - Component '{c.name}' ({c.layer}): {c.responsibility} "
                    f"[Technologies: {tech}] [Communicates with: {communicates}]"
                )
            if ar.data_flow:
                lines.append("  Data flow:")
                for i, flow in enumerate(ar.data_flow, 1):
                    lines.append(f"    - {i}. {flow}")
            if ar.decisions:
                lines.append("  Decisions:")
                for d in ar.decisions:
                    dec = d.decision
                    if d.rationale:
                        dec += f" — {d.rationale}"
                    lines.append(f"    - {dec}")
            parts.append("## Architecture Context (FROZEN)\n\n" + "\n".join(lines))

        return "\n\n".join(parts)

    @staticmethod
    def _is_viable(roadmap: RoadmapResult) -> bool:
        """A roadmap is viable only if it spans multiple phases, each with steps."""
        if not roadmap.phases:
            return False
        if len(roadmap.phases) < MIN_PHASES:
            return False
        for phase in roadmap.phases:
            if not phase.steps:
                return False
        return True

    async def _generate(self, messages: list[Any]) -> RoadmapResult:
        """Invoke the structured model, falling back to a non-fabricating empty result."""
        try:
            logger.info("RoadmapAgent: structured output conversion started")
            roadmap: RoadmapResult = await self.structured_model.ainvoke(messages)
            logger.info("RoadmapAgent: structured output conversion succeeded")
            return roadmap
        except Exception:
            logger.exception("RoadmapAgent: structured output conversion failed")
            # Do not fabricate a roadmap. Reflect the failure in the result.
            return RoadmapResult(
                project_goal="Unable to generate project goal from the available data.",
                overview="Unable to generate a roadmap from the available data.",
                phases=[],
            )

    async def run(self, context: RoadmapContext) -> RoadmapResult:
        """Run the roadmap agent for a project.

        The LLM reasons over the supplied context and produces an
        ``RoadmapResult`` describing the implementation roadmap. If the first
        generation collapses to a degenerate (too few phases / empty steps)
        roadmap, it is retried once with a corrective instruction.
        """

        logger.info("RoadmapAgent: starting run")
        logger.info("RoadmapAgent: context received (idea present=%s)", bool(context.idea))

        messages: list[Any] = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=self._build_user_message(context)),
        ]

        logger.info("RoadmapAgent: LLM invocation started")
        roadmap = await self._generate(messages)

        if not self._is_viable(roadmap):
            logger.warning(
                "RoadmapAgent: generation collapsed (phases=%d); retrying once",
                len(roadmap.phases),
            )
            retry_messages = list(messages) + [
                HumanMessage(content=_CORRECTIVE_RETRY)
            ]
            roadmap = await self._generate(retry_messages)
            if not self._is_viable(roadmap):
                logger.warning(
                    "RoadmapAgent: corrective retry still under-generated (phases=%d); "
                    "returning as-is",
                    len(roadmap.phases),
                )

        logger.info("RoadmapAgent: roadmap generated with %d phases", len(roadmap.phases))

        # Deterministically enforce consistency invariants (single frontend
        # framework, exact project facts such as class count, no geospatial
        # add-ons) against the selected architecture and project idea.
        roadmap = normalize_roadmap(roadmap, context)
        logger.info("RoadmapAgent: consistency guard applied")

        logger.info("RoadmapAgent: final result returned")

        return roadmap
