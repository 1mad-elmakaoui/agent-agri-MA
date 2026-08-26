import math
from datetime import date, timedelta

from app import repository
from app.config import HORIZON_JOURS, MARGE_SECURITE_JOURS
from app.models import DemandeReapprovisionnement, MouvementStock

# Les niveaux sont stockes sans accent pour eviter les surprises d'encodage
# quand ils transitent par le modele ou par un export CSV.
LIBELLES_RISQUE = {
    "critique": "Critique",
    "eleve": "Eleve",
    "modere": "Modere",
    "faible": "Faible",
}


def livraisons_attendues(produit_id: int) -> list[tuple[int, float]]:
    """Quantites attendues, exprimees en nombre de jours a partir d'aujourd'hui.

    Les commandes deja en retard ne sont pas comptees: tant qu'elles ne sont
    pas receptionnees on ne sait pas quand elles arrivent.
    """
    aujourdhui = date.today()
    attendues = []

    for commande in repository.commandes_en_cours(produit_id):
        if commande["statut"] == "en_retard":
            continue

        prevue = date.fromisoformat(commande["date_livraison_prevue"])
        delta = (prevue - aujourdhui).days

        if delta >= 0:
            attendues.append((delta, commande["quantite"]))

    return attendues


def projeter_stock(
    stock_actuel: float,
    demande_quotidienne: float,
    livraisons: list[tuple[int, float]],
    horizon: int = HORIZON_JOURS,
) -> list[dict]:
    """Simule le stock jour par jour en tenant compte des livraisons prevues."""
    projection = []
    stock = stock_actuel

    for jour in range(horizon + 1):
        for jour_livraison, quantite in livraisons:
            if jour_livraison == jour:
                stock += quantite

        if jour > 0:
            stock -= demande_quotidienne

        projection.append({"jour": jour, "stock": round(stock, 1)})

    return projection


def _premier_jour_de_rupture(projection: list[dict]) -> int | None:
    for point in projection:
        if point["stock"] <= 0:
            return point["jour"]

    return None


def calculer_risque_stock(horizon: int = HORIZON_JOURS) -> list[dict]:
    """Classe chaque produit selon le risque de rupture."""
    resultats = []

    for produit in repository.lister_produits():
        demande = produit["demande_quotidienne"]

        if demande <= 0:
            continue

        stock = produit["stock_actuel"]
        delai = produit["delai_livraison_jours"]

        jours_de_stock = stock / demande

        livraisons = livraisons_attendues(produit["id"])
        projection = projeter_stock(stock, demande, livraisons, horizon)
        jour_rupture = _premier_jour_de_rupture(projection)

        couverture = jour_rupture if jour_rupture is not None else float(horizon)

        if jours_de_stock <= delai:
            niveau = "critique"
            recommandation = "Reapprovisionnement urgent"
        elif jours_de_stock <= delai + MARGE_SECURITE_JOURS:
            niveau = "eleve"
            recommandation = "Prevoir un reapprovisionnement cette semaine"
        elif jour_rupture is not None:
            niveau = "modere"
            recommandation = f"Rupture projetee dans {jour_rupture} jours"
        else:
            niveau = "faible"
            recommandation = "Stock suffisant"

        # Une livraison en route peut sauver un produit classe critique.
        if niveau == "critique" and jour_rupture is None:
            niveau = "eleve"
            recommandation = "Stock bas mais livraison en cours"

        resultats.append(
            {
                "produit": produit["nom"],
                "unite": produit["unite"],
                "stock_actuel": stock,
                "demande_quotidienne": demande,
                "jours_de_stock": round(jours_de_stock, 1),
                "delai_livraison_jours": delai,
                "couverture_jours": round(couverture, 1),
                "jour_rupture": jour_rupture,
                "livraisons_en_cours": len(livraisons),
                "niveau_risque": niveau,
                "recommandation": recommandation,
                "fournisseur": produit["fournisseur"],
            }
        )

    ordre = {"critique": 0, "eleve": 1, "modere": 2, "faible": 3}
    resultats.sort(key=lambda r: (ordre[r["niveau_risque"]], r["jours_de_stock"]))

    return resultats


def obtenir_commandes_en_retard() -> list[dict]:
    """Commandes non receptionnees dont la date prevue est passee."""
    repository.rafraichir_statuts_commandes()
    return repository.commandes_en_retard()


def obtenir_fournisseur_produit(nom_produit: str) -> dict | None:
    produit = repository.obtenir_produit(nom_produit)

    if produit is None:
        return None

    return {
        "produit": produit["nom"],
        "fournisseur": produit["fournisseur"],
        "region": produit["region"],
        "delai_livraison_jours": produit["delai_livraison_jours"],
        "quantite_min_commande": produit["quantite_min_commande"],
    }


def calculer_recommandation_reapprovisionnement(
    nom_produit: str,
) -> dict | None:
    """Quantite a commander pour couvrir le delai fournisseur plus la marge."""
    produit = repository.obtenir_produit(nom_produit)

    if produit is None:
        return None

    stock = produit["stock_actuel"]
    demande = produit["demande_quotidienne"]
    delai = produit["delai_livraison_jours"]
    minimum = produit["quantite_min_commande"] or 0

    jours_couverts = delai + MARGE_SECURITE_JOURS
    stock_cible = demande * jours_couverts

    quantite = max(0.0, stock_cible - stock)

    # On tient compte de ce qui est deja commande pour ne pas doubler.
    en_route = sum(q for _, q in livraisons_attendues(produit["id"]))
    quantite = max(0.0, quantite - en_route)

    if 0 < quantite < minimum:
        quantite = minimum

    return {
        "produit": produit["nom"],
        "produit_id": produit["id"],
        "fournisseur": produit["fournisseur"],
        "fournisseur_id": produit["fournisseur_id"],
        "unite": produit["unite"],
        "stock_actuel": stock,
        "demande_quotidienne": demande,
        "jours_de_stock": round(stock / demande, 1) if demande else 0,
        "delai_livraison_jours": delai,
        "marge_securite_jours": MARGE_SECURITE_JOURS,
        "quantite_deja_commandee": en_route,
        "stock_cible": round(stock_cible),
        "quantite_a_commander": math.ceil(quantite),
    }


def evaluer_fiabilite_fournisseurs() -> list[dict]:
    """Ponctualite des fournisseurs calculee sur les commandes receptionnees."""
    par_fournisseur: dict[int, dict] = {}

    for commande in repository.commandes_livrees():
        identifiant = commande["fournisseur_id"]

        stats = par_fournisseur.setdefault(
            identifiant,
            {
                "fournisseur": commande["fournisseur"],
                "region": commande["region"],
                "commandes_livrees": 0,
                "livrees_a_temps": 0,
                "total_retard": 0,
            },
        )

        ecart = commande["ecart_jours"] or 0

        stats["commandes_livrees"] += 1

        if ecart <= 0:
            stats["livrees_a_temps"] += 1
        else:
            stats["total_retard"] += ecart

    resultats = []

    for stats in par_fournisseur.values():
        total = stats["commandes_livrees"]

        resultats.append(
            {
                "fournisseur": stats["fournisseur"],
                "region": stats["region"],
                "commandes_livrees": total,
                "livrees_a_temps": stats["livrees_a_temps"],
                "taux_ponctualite": round(
                    100 * stats["livrees_a_temps"] / total, 1
                ),
                "retard_moyen_jours": round(stats["total_retard"] / total, 1),
            }
        )

    resultats.sort(key=lambda r: r["taux_ponctualite"])

    return resultats


def receptionner_commande(
    commande_id: int,
    quantite_recue: float | None = None,
) -> dict:
    """Receptionne une commande: le stock monte et le mouvement est trace."""
    commande = repository.obtenir_commande(commande_id)

    if commande is None:
        return {"succes": False, "message": f"Commande #{commande_id} introuvable."}

    if commande["date_livraison_reelle"] is not None:
        return {
            "succes": False,
            "message": f"Commande #{commande_id} deja receptionnee.",
        }

    quantite = quantite_recue if quantite_recue is not None else commande["quantite"]

    if quantite <= 0:
        return {"succes": False, "message": "La quantite recue doit etre positive."}

    aujourdhui = date.today()

    repository.marquer_commande_livree(commande_id, aujourdhui)
    nouveau_stock = repository.ajuster_stock(commande["produit_id"], quantite)

    repository.enregistrer_mouvement(
        MouvementStock(
            produit_id=commande["produit_id"],
            type="entree",
            quantite=quantite,
            motif=f"Reception commande #{commande_id}",
        )
    )

    ecart = quantite - commande["quantite"]

    return {
        "succes": True,
        "commande_id": commande_id,
        "produit": commande["produit"],
        "quantite_recue": quantite,
        "ecart_quantite": ecart,
        "nouveau_stock": nouveau_stock,
        "unite": commande["unite"],
    }


def enregistrer_sortie(
    nom_produit: str,
    quantite: float,
    motif: str = "",
    type_mouvement: str = "sortie",
) -> dict:
    """Retire une quantite du stock (vente, perte, correction d'inventaire)."""
    produit = repository.obtenir_produit(nom_produit)

    if produit is None:
        return {"succes": False, "message": f"Produit '{nom_produit}' introuvable."}

    if quantite <= 0:
        return {"succes": False, "message": "La quantite doit etre positive."}

    if quantite > produit["stock_actuel"]:
        return {
            "succes": False,
            "message": (
                f"Stock insuffisant: {produit['stock_actuel']} "
                f"{produit['unite']} disponibles."
            ),
        }

    nouveau_stock = repository.ajuster_stock(produit["id"], -quantite)

    repository.enregistrer_mouvement(
        MouvementStock(
            produit_id=produit["id"],
            type=type_mouvement,
            quantite=quantite,
            motif=motif,
        )
    )

    return {
        "succes": True,
        "produit": produit["nom"],
        "quantite": quantite,
        "nouveau_stock": nouveau_stock,
        "unite": produit["unite"],
    }


def enregistrer_demande(demande: DemandeReapprovisionnement) -> int:
    return repository.creer_demande_reapprovisionnement(demande)


def planifier_commande(
    produit_id: int,
    fournisseur_id: int,
    quantite: float,
    delai_jours: int,
) -> int:
    """Cree une commande dont la livraison est prevue apres le delai fournisseur."""
    return repository.creer_commande(
        produit_id=produit_id,
        fournisseur_id=fournisseur_id,
        quantite=quantite,
        date_livraison_prevue=date.today() + timedelta(days=delai_jours),
    )


def resume_stocks() -> dict:
    """Compteurs utilises par le tableau de bord de la CLI."""
    risques = calculer_risque_stock()

    compte = {"critique": 0, "eleve": 0, "modere": 0, "faible": 0}

    for risque in risques:
        compte[risque["niveau_risque"]] += 1

    return {
        "produits_suivis": len(risques),
        "par_niveau": compte,
        "commandes_en_retard": len(obtenir_commandes_en_retard()),
        "demandes_en_attente": len(repository.lister_demandes("en_attente")),
    }
