import asyncio

from langchain_openai import ChatOpenAI

from app.core.config import settings


async def main():
    model = ChatOpenAI(
        model=settings.openrouter_model,
        api_key=settings.openrouter_api_key,
        base_url=settings.openrouter_base_url,
    )

    response = await model.ainvoke(
        "Find me the best CRDT papers."
    )

    print(response.content)


if __name__ == "__main__":
    asyncio.run(main())