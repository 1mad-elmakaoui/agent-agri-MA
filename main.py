import asyncio

import app.state as state

from app.agent import agent
from app.tools import confirmer_demande_reapprovisionnement


async def main():
    print("=== Agent Agriculture Maroc ===")
    print("Tapez 'quit' pour quitter.\n")

    while True:

        question = input("Vous > ").strip()

        if question.lower() == "quit":
            break

        confirmation = question.lower()

        if confirmation in {
            "oui",
            "je confirme",
            "confirme",
            "oui je confirme",
        }:

            if state.demande_en_attente is not None:

                resultat = (
                    confirmer_demande_reapprovisionnement()
                )

                if resultat["succes"]:
                    print(
                        "\nAgent > "
                        f"Demande de réapprovisionnement "
                        f"#{resultat['demande_id']} "
                        "créée avec succès."
                    )
                else:
                    print(
                        f"\nAgent > {resultat['message']}"
                    )

                print()
                continue

        result = await agent.run(question)

        print("\nAgent >", result.output)
        print()


if __name__ == "__main__":
    asyncio.run(main())