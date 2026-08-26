from app import repository, services
from app.config import HORIZON_JOURS
from app.models import DemandeReapprovisionnement
from app.session import DemandeEnAttente, session


def obtenir_risques_stock() -> list[dict]:
    """Analyse le risque de rupture de tous les produits agricoles suivis.

    Returns:
        Une liste triee du plus critique au moins urgent.
    """
    return services.calculer_risque_stock()


def obtenir_commandes_enretard() -> list[dict]:
    """Liste les commandes non receptionnees dont la date prevue est depassee."""
    return services.obtenir_commandes_en_retard()


def obtenir_fournisseur_de_produit(nom_produit: str) -> dict | None:
    """Donne le fournisseur d'un produit, sa region et son delai de livraison."""
    return services.obtenir_fournisseur_produit(nom_produit)


def obtenir_recommandation_reapprovisionnement(
    nom_produit: str,
) -> dict | None:
    """Calcule la quantite a commander pour un produit."""
    return services.calculer_recommandation_reapprovisionnement(nom_produit)


def obtenir_projection_stock(
    nom_produit: str,
    jours: int = HORIZON_JOURS,
) -> dict | None:
    """Projette le stock d'un produit jour par jour sur l'horizon demande."""
    produit = repository.obtenir_produit(nom_produit)

    if produit is None:
        return None

    livraisons = services.livraisons_attendues(produit["id"])

    projection = services.projeter_stock(
        stock_actuel=produit["stock_actuel"],
        demande_quotidienne=produit["demande_quotidienne"],
        livraisons=livraisons,
        horizon=jours,
    )

    return {
        "produit": produit["nom"],
        "unite": produit["unite"],
        "horizon_jours": jours,
        "livraisons_attendues": [
            {"dans_jours": jour, "quantite": quantite}
            for jour, quantite in livraisons
        ],
        "projection": projection,
    }


def obtenir_fiabilite_fournisseurs() -> list[dict]:
    """Taux de ponctualite et retard moyen de chaque fournisseur."""
    return services.evaluer_fiabilite_fournisseurs()


def obtenir_historique_produit(nom_produit: str, limite: int = 10) -> list[dict]:
    """Derniers mouvements de stock enregistres pour un produit."""
    produit = repository.obtenir_produit(nom_produit)

    if produit is None:
        return []

    return repository.historique_mouvements(produit["id"], limite)


def lister_demandes_reapprovisionnement(statut: str = "en_attente") -> list[dict]:
    """Demandes de reapprovisionnement enregistrees, filtrees par statut."""
    return repository.lister_demandes(statut)


def preparer_demande_reapprovisionnement(
    produit_id: int,
    fournisseur_id: int,
    produit: str,
    fournisseur: str,
    quantite: float,
    justification: str,
) -> dict:
    """Prepare une demande sans l'enregistrer.

    La demande reste en memoire jusqu'a une confirmation explicite.
    """
    session.deposer(
        DemandeEnAttente(
            produit_id=produit_id,
            fournisseur_id=fournisseur_id,
            produit=produit,
            fournisseur=fournisseur,
            quantite=quantite,
            justification=justification,
        )
    )

    return {
        "statut": "confirmation_requise",
        "produit": produit,
        "fournisseur": fournisseur,
        "quantite": quantite,
        "justification": justification,
        "message": (
            "Demande preparee. Une confirmation explicite de l'utilisateur "
            "est necessaire avant la creation."
        ),
    }


def confirmer_demande_reapprovisionnement() -> dict:
    """Enregistre en base la demande actuellement en attente."""
    demande = session.retirer()

    if demande is None:
        return {
            "succes": False,
            "message": "Aucune demande de reapprovisionnement en attente.",
        }

    demande_id = services.enregistrer_demande(
        DemandeReapprovisionnement(
            produit_id=demande.produit_id,
            fournisseur_id=demande.fournisseur_id,
            quantite=demande.quantite,
            justification=demande.justification,
        )
    )

    return {
        "succes": True,
        "demande_id": demande_id,
        "produit": demande.produit,
        "fournisseur": demande.fournisseur,
        "quantite": demande.quantite,
        "statut": "en_attente",
    }


def annuler_demande_reapprovisionnement() -> dict:
    """Abandonne la demande en attente."""
    demande = session.retirer()

    if demande is None:
        return {"succes": False, "message": "Aucune demande en attente."}

    return {
        "succes": True,
        "message": f"Demande pour {demande.produit} annulee.",
    }


OUTILS = [
    obtenir_risques_stock,
    obtenir_commandes_enretard,
    obtenir_fournisseur_de_produit,
    obtenir_recommandation_reapprovisionnement,
    obtenir_projection_stock,
    obtenir_fiabilite_fournisseurs,
    obtenir_historique_produit,
    lister_demandes_reapprovisionnement,
    preparer_demande_reapprovisionnement,
    confirmer_demande_reapprovisionnement,
    annuler_demande_reapprovisionnement,
]
