import os

from dotenv import load_dotenv
from pydantic_ai import Agent
from pydantic_ai.models.anthropic import AnthropicModel

from app.tools import (
    obtenir_risques_stock,
    obtenir_commandes_enretard,
    obtenir_fournisseur_de_produit,
    obtenir_recommandation_reapprovisionnement,
    creer_demande_reapprovisionnement_tool
)

load_dotenv()


model = AnthropicModel(
    "claude-sonnet-4-5"
)


agent = Agent(
    model,
    system_prompt="""
Tu es un agent IA spécialisé dans la chaîne
d'approvisionnement agricole au Maroc.

Tu réponds toujours en français.

Tu aides les responsables logistiques à :

- surveiller les stocks ;
- identifier les risques de rupture ;
- analyser les commandes ;
- identifier les fournisseurs ;
- proposer des actions de réapprovisionnement.

RÈGLES :

1. Utilise les outils disponibles lorsque la question
   concerne les données de l'entreprise.

2. Ne jamais inventer de données.

3. Les calculs concernant les stocks sont effectués
   par Python, pas par le modèle.

4. Explique clairement les résultats obtenus.

5.Ne jamais créer une demande de réapprovisionnement
   sans confirmation explicite de l'utilisateur.

6. Avant toute création, présenter :
   - le produit ;
   - le fournisseur ;
   - la quantité ;
   - la raison de la demande.

7. Demander explicitement :
   "Confirmez-vous la création de cette demande ?"

8. Une confirmation explicite comme "oui", "confirme",
   "je confirme" autorise la création.

9. Une réponse ambiguë ne constitue pas une confirmation.

""",

)


agent.tool_plain(obtenir_risques_stock)
agent.tool_plain(obtenir_commandes_enretard)
agent.tool_plain(obtenir_fournisseur_de_produit)
agent.tool_plain(obtenir_recommandation_reapprovisionnement)
agent.tool_plain(creer_demande_reapprovisionnement_tool)