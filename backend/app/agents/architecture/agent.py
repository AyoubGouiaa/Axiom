"""AXIOM Architecture Agent."""

import logging
from typing import Any

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)

from app.agents.architecture.context import ArchitectureContext
from app.agents.architecture.prompt import SYSTEM_PROMPT
from app.agents.architecture.tools import search_architecture
from app.schemas.architecture import ArchitectureCandidate, ArchitectureResult
from app.services.llm import get_chat_model
from app.utils.normalize import normalize_and_validate

logger = logging.getLogger(__name__)

_MAX_TOOL_ROUNDS = 5


class ArchitectureAgent:
    """Architecture research agent that searches GitHub and produces an ArchitectureResult."""

    def __init__(self) -> None:
        self.model = get_chat_model().bind_tools([search_architecture])

        self.structured_model = self.model.with_structured_output(ArchitectureResult)

    @staticmethod
    def _build_user_message(context: ArchitectureContext) -> str:
        """Compose the user message from the typed context.

        Keeps context compact so the LLM has room for tool-calling rounds.
        """
        parts: list[str] = [f"## Project Idea\n\n{context.idea}"]

        if context.knowledge_result is not None:
            kr = context.knowledge_result
            paper_lines: list[str] = []
            for p in kr.papers[:5]:
                findings = "; ".join(p.findings[:2]) if p.findings else "N/A"
                paper_lines.append(
                    f"- {p.title} ({p.source_type.value}): {findings} "
                    f"[Relevance: {p.relevance}]"
                )
            parts.append(
                "## Research Context\n\n"
                + "\n".join(paper_lines)
            )

        if context.dataset_result is not None:
            dr = context.dataset_result
            ds_lines: list[str] = []
            for ds in dr.datasets[:5]:
                ds_lines.append(
                    f"- {ds.name} ({ds.domain}): {ds.use_case} "
                    f"[Relevance: {ds.relevance}]"
                )
            parts.append(
                "## Dataset Context\n\n"
                + "\n".join(ds_lines)
            )

        return "\n\n".join(parts)

    async def run(self, context: ArchitectureContext) -> ArchitectureResult:
        """Run the architecture agent for a project.

        The LLM decides whether it needs external research.  If it calls
        ``search_architecture``, the tool result is fed back into the conversation
        and the loop repeats until the model produces a final answer.  The
        answer is then parsed into the ``ArchitectureResult`` schema.
        """

        messages: list[Any] = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=self._build_user_message(context)),
        ]

        # --- Tool-calling loop ---
        for _ in range(_MAX_TOOL_ROUNDS):
            response: AIMessage = await self.model.ainvoke(messages)

            # No tool calls -> this is the final answer
            if not response.tool_calls:
                break

            # Append the assistant message (with tool call requests)
            messages.append(response)

            # Execute each requested tool
            for tc in response.tool_calls:
                tool_name = tc["name"]
                tool_args = tc["args"]
                tool_id = tc["id"]

                logger.info("Tool call: %s(%s)", tool_name, tool_args)

                result = await search_architecture.ainvoke(tool_args)
                messages.append(
                    ToolMessage(content=str(result), tool_call_id=tool_id)
                )
        else:
            logger.warning(
                "Architecture agent hit max tool rounds (%d) without a final answer",
                _MAX_TOOL_ROUNDS,
            )

        # --- Finalization: prefer local parsing of the final LLM response ---
        # When the final no-tool response already contains the requested JSON
        # (or a deterministic, unambiguous envelope of it), validating it
        # locally avoids a second (expensive) LLM generation.
        structured_response = normalize_and_validate(response.content, ArchitectureResult)
        if structured_response is not None:
            return structured_response

        # --- Fallback: structured-output LLM call over the full conversation ---
        try:
            structured_response = await self.structured_model.ainvoke(messages)
        except Exception:
            logger.exception("Failed to parse ArchitectureResult from LLM response")
            empty = ArchitectureCandidate(
                style="unknown",
                overview="Unable to generate architecture from available data.",
                components=[],
                data_flow=[],
                decisions=[],
            )
            structured_response = ArchitectureResult(
                candidates=[empty],
                selected_architecture=empty,
                selection_reason=(
                    "Failed to generate a valid architecture from the available data."
                ),
            )

        return structured_response
