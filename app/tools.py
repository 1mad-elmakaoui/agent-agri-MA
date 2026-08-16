from pydantic_ai import RunContext

from app.services import calculer_risque_stock
from app.services import obtenir_commandes_en_retard
from app.services import obtenir_fournisseur_produit
from app.services import calculer_recommandation_reapprovisionnement
from app.database import creer_demande_reapprovisionnement
from app.schemas import DemandeReapprovisionnement

def obtenir_risques_stock() -> list[dict]:
    """
    Analyse les risques de rupture de stock
    des produits agricoles.

    Returns:
        Liste des produits avec leur niveau de risque.
    """

    return calculer_risque_stock()



def obtenir_commandes_enretard() -> list[dict]:
    """
    Recherche les commandes agricoles dont
    la livraison est en retard.
    """

    return obtenir_commandes_en_retard()



def obtenir_fournisseur_de_produit(
    nom_produit: str,
) -> dict | None:
    """
    Recherche le fournisseur d'un produit agricole.
    """

    return obtenir_fournisseur_produit(nom_produit)


def obtenir_recommandation_reapprovisionnement(
    nom_produit: str,
) -> dict | None:
    """
    Calcule la quantité recommandée à commander
    pour un produit agricole.
    """

    return calculer_recommandation_reapprovisionnement(
        nom_produit
    )


def creer_demande_reapprovisionnement_tool(
    produit_id: int,
    fournisseur_id: int,
    quantite: float,
) -> dict:
    """
    Crée une demande de réapprovisionnement
    dans la base de données.
    """

    demande = DemandeReapprovisionnement(
        produit_id=produit_id,
        fournisseur_id=fournisseur_id,
        quantite=quantite,
    )

    demande_id = creer_demande_reapprovisionnement(
        demande
    )

    return {
        "succes": True,
        "demande_id": demande_id,
        "produit_id": produit_id,
        "fournisseur_id": fournisseur_id,
        "quantite": quantite,
        "statut": "en_attente",
    }

