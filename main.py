import asyncio

from app.agent import agent


async def main():
    print("=== Agent Agriculture Maroc ===")
    print("Tapez 'quit' pour quitter.\n")

    while True:

        question = input("Vous > ")

        if question.lower() == "quit":
            break

        result = await agent.run(question)

        print("\nAgent >", result.output)
        print()


if __name__ == "__main__":
    asyncio.run(main())