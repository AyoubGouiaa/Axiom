import asyncio
import json
import logging

from app.agents.knowledge import KnowledgeAgent
from app.agents.dataset import DatasetAgent
from app.agents.dataset.tools import search_datasets
from app.agents.architecture import ArchitectureAgent, ArchitectureContext


# ============================================================
# LOGGING CONFIGURATION
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger("AXIOM-INTEGRATION")


PROJECT_IDEA = """
Build an AI-powered system that analyzes satellite images to detect
and classify different types of land cover. The system should allow
users to upload satellite images through a web interface and receive
predictions from a trained deep learning model. The project should
include data preprocessing, model training, inference, an API backend,
a database for prediction history, and a simple frontend dashboard.
"""


async def trace_dataset_search(query: str) -> str:
    """
    Wrapper around the real search_datasets tool.

    Does NOT modify the Dataset Agent.
    It only logs the query and the exact tool response.
    """

    print("\n" + "=" * 80)
    print("DATASET TOOL CALL")
    print("=" * 80)

    print(f"\nQuery sent to Hugging Face:")
    print(f"  {query!r}")

    try:
        raw_result = await search_datasets.ainvoke({"query": query})

        print("\nRaw search_datasets response:")
        print(raw_result)

        # Try to inspect the JSON response
        try:
            parsed = json.loads(raw_result)

            results = parsed.get("results", [])
            error = parsed.get("error")
            message = parsed.get("message")

            print("\nParsed tool response:")
            print(f"  Results count : {len(results)}")
            print(f"  Error         : {error!r}")
            print(f"  Message       : {message!r}")

            if results:
                print("\nDatasets returned by Hugging Face:")

                for i, dataset in enumerate(results, 1):
                    print(
                        f"\n  [{i}] "
                        f"{dataset.get('name')}"
                    )

                    print(
                        f"      provider : "
                        f"{dataset.get('provider')}"
                    )

                    print(
                        f"      domain   : "
                        f"{dataset.get('domain')}"
                    )

                    print(
                        f"      gated    : "
                        f"{dataset.get('gated')!r}"
                    )

                    print(
                        f"      relevance: "
                        f"{dataset.get('relevance')}"
                    )

                    print(
                        f"      url      : "
                        f"{dataset.get('url')}"
                    )

        except Exception as exc:
            print(
                f"\nCould not parse tool response as JSON: {exc}"
            )

        return raw_result

    except Exception as exc:
        print("\n!!! DATASET TOOL EXCEPTION !!!")
        print(type(exc).__name__)
        print(str(exc))
        raise


async def trace_dataset_agent(idea: str):
    """
    Runs DatasetAgent while tracing its actual tool calls.

    We temporarily replace the tool's coroutine with our tracing wrapper.
    """

    print("\n" + "#" * 80)
    print("# DATASET AGENT TRACE")
    print("#" * 80)

    # Import internals only for diagnostic tracing.
    from app.agents.dataset import agent as dataset_agent_module

    agent = DatasetAgent()

    # --------------------------------------------------------
    # IMPORTANT:
    # DatasetAgent has already bound search_datasets to its model.
    #
    # Therefore we cannot reliably intercept the bound tool just
    # by replacing the global function after agent construction.
    #
    # Instead, we log the DatasetAgent logger output and also
    # inspect the returned result below.
    # --------------------------------------------------------

    print("\nStarting DatasetAgent.run()...")
    print("Project idea:")
    print(idea)

    try:
        result = await agent.run(idea)

        print("\n" + "=" * 80)
        print("DATASET AGENT FINISHED")
        print("=" * 80)

        print(f"\nDatasetResult type:")
        print(f"  {type(result)}")

        print(f"\nDatasets found:")
        print(f"  {len(result.datasets)}")

        print("\nFull DatasetResult:")
        print(result.model_dump_json(indent=2))

        if result.datasets:
            print("\nIndividual datasets:")

            for i, dataset in enumerate(result.datasets, 1):
                print(f"\n  [{i}] {dataset.name}")
                print(f"      provider      : {dataset.provider}")
                print(f"      domain        : {dataset.domain}")
                print(f"      relevance     : {dataset.relevance}")
                print(f"      use_case      : {dataset.use_case}")
                print(f"      characteristics: {dataset.characteristics}")
                print(f"      gated         : {getattr(dataset, 'gated', None)}")
                print(f"      access_info   : {getattr(dataset, 'access_info', None)}")
                print(f"      url           : {dataset.url}")
        else:
            print("\n!!! DATASET RESULT IS EMPTY !!!")
            print(
                "DatasetAgent returned DatasetResult(datasets=[])."
            )

        return result

    except Exception as exc:
        print("\n!!! DATASET AGENT EXCEPTION !!!")
        print(f"Type : {type(exc).__name__}")
        print(f"Error: {exc}")
        raise


async def main():

    print("=" * 80)
    print("AXIOM — FULL INTEGRATION DIAGNOSTIC")
    print("KNOWLEDGE → DATASET → ARCHITECTURE")
    print("=" * 80)

    print("\nPROJECT IDEA")
    print("-" * 80)
    print(PROJECT_IDEA)

    # ========================================================
    # 1. KNOWLEDGE AGENT
    # ========================================================

    print("\n\n" + "#" * 80)
    print("# [1/3] KNOWLEDGE AGENT")
    print("#" * 80)

    knowledge_agent = KnowledgeAgent()

    knowledge_result = await knowledge_agent.run(PROJECT_IDEA)

    print("\n✓ Knowledge Agent finished")
    print(f"  Papers found: {len(knowledge_result.papers)}")

    for i, paper in enumerate(knowledge_result.papers, 1):
        print(f"\n  [{i}] {paper.title}")
        print(f"      relevance: {paper.relevance}")

    # ========================================================
    # 2. DATASET AGENT
    # ========================================================

    print("\n\n" + "#" * 80)
    print("# [2/3] DATASET AGENT")
    print("#" * 80)

    dataset_result = await trace_dataset_agent(PROJECT_IDEA)

    # ========================================================
    # 3. ARCHITECTURE CONTEXT
    # ========================================================

    print("\n\n" + "#" * 80)
    print("# ARCHITECTURE CONTEXT INSPECTION")
    print("#" * 80)

    architecture_context = ArchitectureContext(
        idea=PROJECT_IDEA,
        knowledge_result=knowledge_result,
        dataset_result=dataset_result,
    )

    print("\nArchitectureContext created.")

    print(
        f"\n  knowledge_result.papers: "
        f"{len(architecture_context.knowledge_result.papers)}"
    )

    print(
        f"  dataset_result.datasets: "
        f"{len(architecture_context.dataset_result.datasets)}"
    )

    # Print the exact message that ArchitectureAgent will send
    # to the LLM.
    architecture_agent = ArchitectureAgent()

    serialized_context = architecture_agent._build_user_message(
        architecture_context
    )

    print("\n" + "=" * 80)
    print("SERIALIZED ARCHITECTURE CONTEXT")
    print("=" * 80)

    print(serialized_context)

    # ========================================================
    # 4. ARCHITECTURE AGENT
    # ========================================================

    print("\n\n" + "#" * 80)
    print("# [3/3] ARCHITECTURE AGENT")
    print("#" * 80)

    print("\nStarting ArchitectureAgent.run()...")

    architecture_result = await architecture_agent.run(
        architecture_context
    )

    print("\n✓ Architecture Agent finished")

    # ========================================================
    # 5. FINAL RESULT
    # ========================================================

    print("\n\n" + "=" * 80)
    print("FINAL ARCHITECTURE RESULT")
    print("=" * 80)

    print(
        f"\nCandidates considered: "
        f"{len(architecture_result.candidates)}"
    )

    for ci, cand in enumerate(architecture_result.candidates, 1):
        print(
            f"\n  Candidate {ci}: {cand.style}"
            f" ({len(cand.components)} components, {len(cand.decisions)} decisions)"
        )

    print(
        f"\nSELECTED ARCHITECTURE:\n"
        f"{architecture_result.selected_architecture.style}"
    )

    print(
        f"\nSelection reason:\n"
        f"{architecture_result.selection_reason}"
    )

    sel = architecture_result.selected_architecture

    print(
        f"\nOverview:\n"
        f"{sel.overview}"
    )

    print("\nSelected Components:")

    for component in sel.components:

        print(f"\n  • {component.name}")
        print(f"    Layer: {component.layer}")
        print(
            f"    Responsibility: "
            f"{component.responsibility}"
        )
        print(
            f"    Technologies: "
            f"{component.technologies}"
        )
        print(
            f"    Communicates with: "
            f"{component.communicates_with}"
        )

    print("\nData Flow:")

    for i, flow in enumerate(
        sel.data_flow,
        1,
    ):
        print(f"  {i}. {flow}")

    print("\nArchitecture Decisions:")

    for i, decision in enumerate(
        sel.decisions,
        1,
    ):
        print(f"\n  {i}. {decision.decision}")
        print(f"     Rationale: {decision.rationale}")
        print(
            f"     Trade-offs: "
            f"{decision.tradeoffs}"
        )

    # ========================================================
    # FINAL DIAGNOSTIC SUMMARY
    # ========================================================

    print("\n\n" + "=" * 80)
    print("DIAGNOSTIC SUMMARY")
    print("=" * 80)

    print(
        f"\nKnowledge Agent:"
        f" {len(knowledge_result.papers)} papers"
    )

    print(
        f"Dataset Agent:"
        f" {len(dataset_result.datasets)} datasets"
    )

    print(
        f"Architecture Context:"
        f" {len(architecture_context.dataset_result.datasets)} datasets"
    )

    print(
        f"Architecture Agent:"
        f" {len(architecture_result.candidates)} candidates, "
        f"selected={architecture_result.selected_architecture.style} "
        f"({len(architecture_result.selected_architecture.components)} components)"
    )

    if len(dataset_result.datasets) == 0:
        print("\n!!! DATASET PIPELINE PROBLEM DETECTED !!!")
        print(
            "The DatasetAgent returned an empty DatasetResult."
        )
        print(
            "The problem occurs BEFORE ArchitectureAgent."
        )
    else:
        print(
            "\n✓ Dataset pipeline produced real datasets."
        )

    print("\n" + "=" * 80)
    print("INTEGRATION DIAGNOSTIC FINISHED")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(main())