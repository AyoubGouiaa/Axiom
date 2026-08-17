import asyncio

from app.agents.dataset import DatasetAgent


async def main() -> None:
    agent = DatasetAgent()

    result = await agent.run(
        "I’m building a machine-learning component for AXIOM that needs to classify software requirements into functional requirements, non-functional requirements, and security requirements. I need 5 suitable public datasets that could realistically be used to train or evaluate such a model. For each dataset, give me its name, owner, description, type of data, relevant characteristics, URL, and explain exactly how it could be used for this classification task. Prioritize datasets specifically related to software requirements or requirements engineering, and rank the results from most to least relevant."
    )

    print(result)


if __name__ == "__main__":
    asyncio.run(main())