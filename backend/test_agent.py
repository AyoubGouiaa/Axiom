import asyncio

from app.agents.dataset import DatasetAgent


async def main() -> None:
    agent = DatasetAgent()

    result = await agent.run(
        "I am building a machine learning project for binary sentiment analysis of English movie reviews. I need publicly available datasets that can be used to train and evaluate a model that classifies movie reviews as positive or negative. Find relevant datasets, prioritize datasets with labeled sentiment classes, and provide the dataset name, description, source, task type, modalities, approximate size, and license when available. Prefer well-known, actively available datasets suitable for machine-learning experimentation."
    )

    print(result)


if __name__ == "__main__":
    asyncio.run(main())