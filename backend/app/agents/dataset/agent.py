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
from langchain_openai import ChatOpenAI

from app.agents.dataset.prompt import SYSTEM_PROMPT
from app.agents.dataset.tools import search_datasets
from app.core.config import settings
from app.schemas.dataset import DatasetResult

logger = logging.getLogger(__name__)

_MAX_TOOL_ROUNDS = 5


class DatasetAgent:
    """Dataset research agent that searches Hugging Face and produces a DatasetResult."""

    def __init__(self) -> None:
        self.model = ChatOpenAI(
            model=settings.openrouter_model,
            api_key=settings.openrouter_api_key,
            base_url=settings.openrouter_base_url,
            temperature=0.2,
        ).bind_tools([search_datasets])

        self.structured_model = self.model.with_structured_output(DatasetResult)

    async def run(self, idea: str) -> DatasetResult:
        """Run the dataset agent for a project idea.

        The LLM decides whether it needs external dataset search.  If it calls
        ``search_datasets``, the tool result is fed back and the loop repeats
        until the model produces a final answer, which is parsed into the
        ``DatasetResult`` schema.
        """

        messages: list[Any] = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=idea),
        ]

        # --- Tool-calling loop ---
        for _ in range(_MAX_TOOL_ROUNDS):
            response: AIMessage = await self.model.ainvoke(messages)

            if not response.tool_calls:
                break

            messages.append(response)

            for tc in response.tool_calls:
                tool_name = tc["name"]
                tool_args = tc["args"]
                tool_id = tc["id"]

                logger.info("Tool call: %s(%s)", tool_name, tool_args)

                result = await search_datasets.ainvoke(tool_args)
                messages.append(
                    ToolMessage(content=str(result), tool_call_id=tool_id)
                )
        else:
            logger.warning(
                "Dataset agent hit max tool rounds (%d) without a final answer",
                _MAX_TOOL_ROUNDS,
            )

        # --- Structured output conversion ---
        try:
            structured_response: DatasetResult = await self.structured_model.ainvoke(
                messages
            )
        except Exception:
            logger.exception("Failed to parse DatasetResult from LLM response")
            last_content = response.content if isinstance(response.content, str) else ""
            try:
                parsed = json.loads(last_content)
                structured_response = DatasetResult.model_validate(parsed)
            except Exception:
                structured_response = DatasetResult(datasets=[])

        return structured_response
