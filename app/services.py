from app.database import get_connection


def calculer_risque_stock() -> list[dict]:
    """
    Analyse le niveau de stock de chaque produit.

    Le risque est déterminé à partir du nombre de jours
    de stock disponibles.
    """

    connection = get_connection()

    produits = connection.execute(
        """
        SELECT
            p.id,
            p.nom,
            p.unite,
            p.stock_actuel,
            p.demande_quotidienne,
            p.seuil_reapprovisionnement,
            f.nom AS fournisseur,
            f.delai_livraison_jours
        FROM produits p
        JOIN fournisseurs f
            ON p.fournisseur_id = f.id
        """
    ).fetchall()

    connection.close()

    resultats = []

    for produit in produits:

        # Protection contre une division par zéro.
        if produit["demande_quotidienne"] <= 0:
            continue

        jours_de_stock = (
            produit["stock_actuel"]
            / produit["demande_quotidienne"]
        )

        delai_livraison = produit[
            "delai_livraison_jours"
        ]

        if jours_de_stock <= delai_livraison:
            niveau_risque = "critique"
            recommandation = (
                "Réapprovisionnement urgent"
            )

        elif jours_de_stock <= (
            delai_livraison + 3
        ):
            niveau_risque = "élevé"
            recommandation = (
                "Prévoir un réapprovisionnement prochainement"
            )

        else:
            niveau_risque = "faible"
            recommandation = (
                "Stock suffisant"
            )

        resultats.append(
            {
                "produit": produit["nom"],
                "stock_actuel": produit["stock_actuel"],
                "unite": produit["unite"],
                "demande_quotidienne": (
                    produit["demande_quotidienne"]
                ),
                "jours_de_stock": round(
                    jours_de_stock,
                    1,
                ),
                "delai_livraison_jours": (
                    delai_livraison
                ),
                "niveau_risque": niveau_risque,
                "recommandation": recommandation,
                "fournisseur": produit["fournisseur"],
            }
        )

    return resultats


def obtenir_commandes_en_retard() -> list[dict]:
    """Retourne les commandes dont la livraison est en retard."""

    connection = get_connection()

    commandes = connection.execute(
        """
        SELECT
            c.id,
            p.nom AS produit,
            c.quantite,
            f.nom AS fournisseur,
            c.date_livraison_prevue,
            c.statut
        FROM commandes c
        JOIN produits p
            ON c.produit_id = p.id
        JOIN fournisseurs f
            ON c.fournisseur_id = f.id
        WHERE c.statut = 'en_retard'
        ORDER BY c.date_livraison_prevue
        """
    ).fetchall()

    connection.close()

    return [
        dict(commande)
        for commande in commandes
    ]


def obtenir_fournisseur_produit(
    nom_produit: str,
) -> dict | None:
    """
    Recherche le fournisseur associé à un produit.
    """

    connection = get_connection()

    produit = connection.execute(
        """
        SELECT
            p.nom AS produit,
            f.nom AS fournisseur,
            f.region,
            f.delai_livraison_jours
        FROM produits p
        JOIN fournisseurs f
            ON p.fournisseur_id = f.id
        WHERE LOWER(p.nom) = LOWER(?)
        """,
        (nom_produit,),
    ).fetchone()

    connection.close()

    if produit is None:
        return None

    return dict(produit)


def calculer_recommandation_reapprovisionnement(
    nom_produit: str,
) -> dict | None:
    """
    Calcule une recommandation de réapprovisionnement
    pour un produit agricole.

    La quantité recommandée permet de couvrir :
    - le délai de livraison du fournisseur ;
    - une marge de sécurité de 3 jours.
    """

    connection = get_connection()

    produit = connection.execute(
        """
        SELECT
            p.nom AS produit,
            p.stock_actuel,
            p.demande_quotidienne,
            f.nom AS fournisseur,
            f.delai_livraison_jours
        FROM produits p
        JOIN fournisseurs f
            ON p.fournisseur_id = f.id
        WHERE LOWER(p.nom) = LOWER(?)
        """,
        (nom_produit,),
    ).fetchone()

    connection.close()

    if produit is None:
        return None

    stock_actuel = produit["stock_actuel"]
    demande_quotidienne = produit["demande_quotidienne"]
    delai_livraison = produit["delai_livraison_jours"]

    marge_securite = 3

    jours_couverts = delai_livraison + marge_securite

    stock_cible = (
        demande_quotidienne * jours_couverts
    )

    quantite_a_commander = max(
        0,
        stock_cible - stock_actuel,
    )

    jours_de_stock = (
        stock_actuel / demande_quotidienne
        if demande_quotidienne > 0
        else 0
    )

    return {
        "produit": produit["produit"],
        "stock_actuel": stock_actuel,
        "demande_quotidienne": demande_quotidienne,
        "jours_de_stock": round(jours_de_stock, 1),
        "delai_livraison_jours": delai_livraison,
        "marge_securite_jours": marge_securite,
        "stock_cible": round(stock_cible, 0),
        "quantite_a_commander": round(
            quantite_a_commander,
            0,
        ),
        "fournisseur": produit["fournisseur"],
    }

