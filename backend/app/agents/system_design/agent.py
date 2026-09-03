"""AXIOM System Design Agent."""

import logging
import re
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.system_design.context import SystemDesignContext
from app.agents.system_design.prompt import SYSTEM_PROMPT
from app.schemas.system_design import SystemDesignResult
from app.services.llm import get_chat_model

logger = logging.getLogger(__name__)

# Strip a leading Markdown fence so only raw Mermaid source is returned even if
# the LLM wraps it.
_MERMAID_FENCE_RE = re.compile(
    r"^\s*```(?:mermaid)?\s*\n?(.*?)\n?\s*```\s*$", re.DOTALL
)


class SystemDesignAgent:
    """System Design Agent: produces a Mermaid class diagram for the project.

    This is a single reasoning / structured-output agent. It has no tools and
    never performs external research. It consumes the context produced by the
    upstream agents (idea, research, dataset, selected architecture, roadmap) and
    returns a ``SystemDesignResult`` containing the raw Mermaid classDiagram and
    an explanation.
    """

    def __init__(self) -> None:
        self.model = get_chat_model()
        self.structured_model = self.model.with_structured_output(SystemDesignResult)

    @staticmethod
    def _build_user_message(context: SystemDesignContext) -> str:
        """Compose the user message from the typed context.

        Keeps context compact so the LLM can focus on deriving the class diagram
        rather than drowning in raw metadata. The full selected architecture is
        serialized (style, overview, components with technologies, data flow,
        decisions) and the roadmap's phases/steps/scope are summarized.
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

        if context.roadmap_result is not None:
            rm = context.roadmap_result
            lines: list[str] = [f"- Project goal: {rm.project_goal}"]
            lines.append("  Phases:")
            for ph in rm.phases:
                lines.append(f"    - Phase {ph.phase_number} ({ph.title}): {ph.description}")
                for st in ph.steps:
                    lines.append(f"        • Step {st.step_number}: {st.title}")
            parts.append("## Roadmap Context (SCOPE)\n\n" + "\n".join(lines))

        return "\n\n".join(parts)

    @staticmethod
    def _normalize_mermaid(code: str) -> str:
        """Return raw, fence-free Mermaid source regardless of LLM wrapping."""
        code = code.strip()
        m = _MERMAID_FENCE_RE.match(code)
        if m:
            return m.group(1).strip()
        return code

    async def _generate(self, messages: list[Any]) -> SystemDesignResult:
        """Invoke the structured model, falling back to a non-fabricating result."""
        try:
            logger.info("SystemDesignAgent: structured output conversion started")
            result: SystemDesignResult = await self.structured_model.ainvoke(messages)
            logger.info("SystemDesignAgent: structured output conversion succeeded")
            return result
        except Exception:
            logger.exception("SystemDesignAgent: structured output conversion failed")
            # Do not fabricate a class diagram. Reflect the failure in the result.
            return SystemDesignResult(
                diagram_type="class",
                mermaid_code="classDiagram\n    class Undefined {\n        +String status\n    }",
                explanation=(
                    "Unable to generate the class diagram from the available data."
                ),
            )

    async def run(self, context: SystemDesignContext) -> SystemDesignResult:
        """Run the system design agent for a project.

        The LLM reasons over the supplied context and produces a
        ``SystemDesignResult`` containing a raw Mermaid class diagram and its
        explanation. The Mermaid source is normalized (fences stripped) before
        being returned so it is directly renderable.
        """
        logger.info("SystemDesignAgent: starting run")
        logger.info("SystemDesignAgent: context received (idea present=%s)", bool(context.idea))

        messages: list[Any] = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=self._build_user_message(context)),
        ]

        logger.info("SystemDesignAgent: LLM invocation started")
        result = await self._generate(messages)

        result.mermaid_code = self._normalize_mermaid(result.mermaid_code)
        logger.info("SystemDesignAgent: final result returned")
        return result
