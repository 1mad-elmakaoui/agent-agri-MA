import asyncio
import os

from dotenv import load_dotenv
from pydantic_ai import Agent
from pydantic_ai.models.anthropic import AnthropicModel


# Load variables from .env
load_dotenv()


async def main():
    api_key = os.getenv("ANTHROPIC_API_KEY")

    print("API key loaded:", bool(api_key))
    print("Model:", os.getenv("LLM_MODEL"))

    if not api_key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY n'est pas définie."
        )

    model = AnthropicModel(
        "claude-sonnet-4-5"
    )

    agent = Agent(
        model,
        system_prompt="Réponds toujours en français.",
    )

    result = await agent.run(
        "Explique en une phrase ce qu'est "
        "une chaîne d'approvisionnement agricole."
    )

    print("\nRéponse de Claude:")
    print(result.output)


if __name__ == "__main__":
    asyncio.run(main())