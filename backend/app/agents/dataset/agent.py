"""AXIOM Dataset Agent."""

import json
import logging
from typing import Any

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)

from app.agents.dataset.prompt import SYSTEM_PROMPT
from app.agents.dataset.tools import search_datasets
from app.schemas.dataset import DatasetResult
from app.services.llm import get_chat_model
from app.utils.normalize import normalize_and_validate

logger = logging.getLogger(__name__)

_MAX_TOOL_ROUNDS = 5


class DatasetAgent:
    """Dataset research agent that searches Hugging Face and produces a DatasetResult."""

    def __init__(self) -> None:
        self.model = get_chat_model().bind_tools([search_datasets])

        self.structured_model = self.model.with_structured_output(DatasetResult)

    async def run(self, idea: str) -> DatasetResult:
        """Run the dataset agent for a project idea.

        The LLM decides whether it needs external dataset search.  If it calls
        ``search_datasets``, the tool result is fed back and the loop repeats
        until the model produces a final answer, which is parsed into the
        ``DatasetResult`` schema.
        """

        logger.info("DatasetAgent: starting run")

        messages: list[Any] = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=idea),
        ]

        # --- Tool-calling loop ---
        total_tool_results = 0
        for _ in range(_MAX_TOOL_ROUNDS):
            logger.info("DatasetAgent: invoking decision model")
            response: AIMessage = await self.model.ainvoke(messages)

            if not response.tool_calls:
                logger.info("DatasetAgent: LLM chose NOT to call search_datasets")
                break

            logger.info(
                "DatasetAgent: model decision received, tool_calls=%d",
                len(response.tool_calls),
            )

            messages.append(response)

            for tc in response.tool_calls:
                tool_name = tc["name"]
                tool_args = tc["args"]
                tool_id = tc["id"]

                logger.info("DatasetAgent: calling %s, args=%s", tool_name, tool_args)

                result = await search_datasets.ainvoke(tool_args)

                try:
                    parsed = json.loads(result)
                    n_results = len(parsed.get("results", []))
                    error = parsed.get("error")
                except Exception:
                    n_results = -1
                    error = None
                total_tool_results += max(n_results, 0)
                logger.info(
                    "DatasetAgent: %s returned %s results%s",
                    tool_name,
                    n_results,
                    f" (error={error})" if error else "",
                )

                messages.append(
                    ToolMessage(content=str(result), tool_call_id=tool_id)
                )
        else:
            logger.warning(
                "DatasetAgent: hit max tool rounds (%d) without a final answer",
                _MAX_TOOL_ROUNDS,
            )

        logger.info("DatasetAgent: messages sent to finalization=%d", len(messages))

        # --- Finalization: prefer local parsing of the final LLM response ---
        # When the final no-tool response already contains the requested JSON
        # (or a deterministic, unambiguous envelope of it), validating it
        # locally avoids a second (expensive) LLM generation.
        structured_response = normalize_and_validate(response.content, DatasetResult)
        if structured_response is not None:
            logger.info(
                "DatasetAgent: local extraction succeeded (%d datasets)", 
                len(structured_response.datasets),
            )
            return structured_response

        # --- Fallback: structured-output LLM call over the full conversation ---
        try:
            logger.info("DatasetAgent: starting structured output conversion")
            structured_response: DatasetResult = await self.structured_model.ainvoke(
                messages
            )
        except Exception as exc:
            logger.exception(
                "DatasetAgent: structured output conversion failed: %s", exc
            )
            logger.warning(
                "DatasetAgent: fallback failed, returning empty DatasetResult"
            )
            structured_response = DatasetResult(datasets=[])

        logger.info(
            "DatasetAgent: structured output returned %d datasets (tool returned %d across all calls)",
            len(structured_response.datasets),
            total_tool_results,
        )

        if not structured_response.datasets:
            if total_tool_results > 0:
                logger.warning(
                    "DatasetAgent: tool returned %d results but structured output produced 0 datasets",
                    total_tool_results,
                )
            elif total_tool_results == 0:
                logger.info(
                    "DatasetAgent: 0 datasets because the tool returned no results for the queries used"
                )

        return structured_response
