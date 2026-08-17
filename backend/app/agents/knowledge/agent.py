"""AXIOM Knowledge / Research Papers Agent."""

import json
import logging
from typing import Any

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_openai import ChatOpenAI

from app.agents.knowledge.prompt import SYSTEM_PROMPT
from app.agents.knowledge.tools import search_papers
from app.core.config import settings
from app.schemas.research import ResearchResult

logger = logging.getLogger(__name__)

# Maximum tool-calling iterations to prevent infinite loops.
_MAX_TOOL_ROUNDS = 5


class KnowledgeAgent:
    """Research agent that searches for papers and produces a structured ResearchResult."""

    def __init__(self) -> None:
        self.model = ChatOpenAI(
            model=settings.openrouter_model,
            api_key=settings.openrouter_api_key,
            base_url=settings.openrouter_base_url,
            temperature=0.2,
        ).bind_tools([search_papers])

        self.structured_model = self.model.with_structured_output(ResearchResult)

    async def run(self, idea: str) -> ResearchResult:
        """Run the knowledge agent for a project idea.

        The LLM decides whether it needs external research.  If it calls
        ``search_papers``, the tool result is fed back into the conversation
        and the loop repeats until the model produces a final answer.  The
        answer is then parsed into the ``ResearchResult`` schema.
        """

        messages: list[Any] = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=idea),
        ]

        # --- Tool-calling loop ---
        for _ in range(_MAX_TOOL_ROUNDS):
            response: AIMessage = await self.model.ainvoke(messages)

            # No tool calls → this is the final answer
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

                result = await search_papers.ainvoke(tool_args)
                messages.append(
                    ToolMessage(content=str(result), tool_call_id=tool_id)
                )
        else:
            logger.warning(
                "Knowledge agent hit max tool rounds (%d) without a final answer",
                _MAX_TOOL_ROUNDS,
            )

        # --- Structured output conversion ---
        try:
            structured_response: ResearchResult = await self.structured_model.ainvoke(
                messages
            )
        except Exception:
            logger.exception("Failed to parse ResearchResult from LLM response")
            # Fall back: try to extract from the last AI message content
            last_content = response.content if isinstance(response.content, str) else ""
            try:
                parsed = json.loads(last_content)
                structured_response = ResearchResult.model_validate(parsed)
            except Exception:
                structured_response = ResearchResult(papers=[])

        return structured_response
