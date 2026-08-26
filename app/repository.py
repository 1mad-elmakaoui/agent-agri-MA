from datetime import date, datetime

from app.db import lecture, transaction
from app.models import DemandeReapprovisionnement, MouvementStock

STATUTS_EN_COURS = ("en_attente", "en_transit", "en_retard")

REQUETE_PRODUITS = """
    SELECT
        p.id,
        p.nom,
        p.categorie,
        p.unite,
        p.stock_actuel,
        p.demande_quotidienne,
        p.seuil_reapprovisionnement,
        p.perissable,
        p.duree_conservation_jours,
        f.id AS fournisseur_id,
        f.nom AS fournisseur,
        f.region,
        f.delai_livraison_jours,
        f.quantite_min_commande
    FROM produits p
    JOIN fournisseurs f ON p.fournisseur_id = f.id
"""


def lister_produits() -> list[dict]:
    """Tous les produits avec les infos de leur fournisseur."""
    with lecture() as connection:
        lignes = connection.execute(
            REQUETE_PRODUITS + " ORDER BY p.nom"
        ).fetchall()

    return [dict(ligne) for ligne in lignes]


def obtenir_produit(nom_produit: str) -> dict | None:
    """Cherche un produit par nom, sans tenir compte de la casse."""
    with lecture() as connection:
        ligne = connection.execute(
            REQUETE_PRODUITS + " WHERE LOWER(p.nom) = LOWER(?)",
            (nom_produit,),
        ).fetchone()

    return dict(ligne) if ligne else None


def chercher_produits(fragment: str) -> list[dict]:
    """Recherche approximative, pour rattraper les fautes de frappe."""
    with lecture() as connection:
        lignes = connection.execute(
            REQUETE_PRODUITS + " WHERE p.nom LIKE ? ORDER BY p.nom",
            (f"%{fragment}%",),
        ).fetchall()

    return [dict(ligne) for ligne in lignes]


def lister_fournisseurs(actifs_seulement: bool = True) -> list[dict]:
    requete = "SELECT * FROM fournisseurs"

    if actifs_seulement:
        requete += " WHERE actif = 1"

    requete += " ORDER BY nom"

    with lecture() as connection:
        return [dict(ligne) for ligne in connection.execute(requete).fetchall()]


def commandes_en_cours(produit_id: int | None = None) -> list[dict]:
    """Commandes passees qui ne sont pas encore receptionnees."""
    marqueurs = ",".join("?" * len(STATUTS_EN_COURS))

    requete = f"""
        SELECT
            c.id,
            c.produit_id,
            p.nom AS produit,
            c.quantite,
            f.nom AS fournisseur,
            c.date_commande,
            c.date_livraison_prevue,
            c.statut
        FROM commandes c
        JOIN produits p ON c.produit_id = p.id
        JOIN fournisseurs f ON c.fournisseur_id = f.id
        WHERE c.statut IN ({marqueurs})
    """

    parametres: list = list(STATUTS_EN_COURS)

    if produit_id is not None:
        requete += " AND c.produit_id = ?"
        parametres.append(produit_id)

    requete += " ORDER BY c.date_livraison_prevue"

    with lecture() as connection:
        lignes = connection.execute(requete, parametres).fetchall()

    return [dict(ligne) for ligne in lignes]


def commandes_en_retard(date_reference: date | None = None) -> list[dict]:
    """Commandes non livrees dont la date prevue est depassee."""
    reference = (date_reference or date.today()).isoformat()

    with lecture() as connection:
        lignes = connection.execute(
            """
            SELECT
                c.id,
                p.nom AS produit,
                c.quantite,
                p.unite,
                f.nom AS fournisseur,
                c.date_livraison_prevue,
                c.statut,
                CAST(julianday(?) - julianday(c.date_livraison_prevue) AS INTEGER)
                    AS jours_de_retard
            FROM commandes c
            JOIN produits p ON c.produit_id = p.id
            JOIN fournisseurs f ON c.fournisseur_id = f.id
            WHERE c.date_livraison_reelle IS NULL
              AND c.date_livraison_prevue < ?
            ORDER BY c.date_livraison_prevue
            """,
            (reference, reference),
        ).fetchall()

    return [dict(ligne) for ligne in lignes]


def commandes_livrees() -> list[dict]:
    with lecture() as connection:
        lignes = connection.execute(
            """
            SELECT
                c.id,
                f.id AS fournisseur_id,
                f.nom AS fournisseur,
                f.region,
                c.date_livraison_prevue,
                c.date_livraison_reelle,
                CAST(julianday(c.date_livraison_reelle)
                     - julianday(c.date_livraison_prevue) AS INTEGER) AS ecart_jours
            FROM commandes c
            JOIN fournisseurs f ON c.fournisseur_id = f.id
            WHERE c.date_livraison_reelle IS NOT NULL
            """
        ).fetchall()

    return [dict(ligne) for ligne in lignes]


def obtenir_commande(commande_id: int) -> dict | None:
    with lecture() as connection:
        ligne = connection.execute(
            """
            SELECT c.*, p.nom AS produit, p.unite, f.nom AS fournisseur
            FROM commandes c
            JOIN produits p ON c.produit_id = p.id
            JOIN fournisseurs f ON c.fournisseur_id = f.id
            WHERE c.id = ?
            """,
            (commande_id,),
        ).fetchone()

    return dict(ligne) if ligne else None


def creer_commande(
    produit_id: int,
    fournisseur_id: int,
    quantite: float,
    date_livraison_prevue: date,
) -> int:
    with transaction() as connection:
        curseur = connection.execute(
            """
            INSERT INTO commandes
                (produit_id, fournisseur_id, quantite,
                 date_commande, date_livraison_prevue, statut)
            VALUES (?, ?, ?, ?, ?, 'en_attente')
            """,
            (
                produit_id,
                fournisseur_id,
                quantite,
                date.today().isoformat(),
                date_livraison_prevue.isoformat(),
            ),
        )

        return curseur.lastrowid


def marquer_commande_livree(
    commande_id: int,
    date_reception: date,
) -> None:
    with transaction() as connection:
        connection.execute(
            """
            UPDATE commandes
            SET date_livraison_reelle = ?, statut = 'livree'
            WHERE id = ?
            """,
            (date_reception.isoformat(), commande_id),
        )


def rafraichir_statuts_commandes(date_reference: date | None = None) -> int:
    """Repasse en 'en_retard' les commandes dont la date prevue est passee."""
    reference = (date_reference or date.today()).isoformat()

    with transaction() as connection:
        curseur = connection.execute(
            """
            UPDATE commandes
            SET statut = 'en_retard'
            WHERE date_livraison_reelle IS NULL
              AND date_livraison_prevue < ?
              AND statut != 'en_retard'
            """,
            (reference,),
        )

        return curseur.rowcount


def ajuster_stock(produit_id: int, delta: float) -> float:
    """Applique une variation de stock et renvoie le nouveau niveau."""
    with transaction() as connection:
        connection.execute(
            """
            UPDATE produits
            SET stock_actuel = MAX(0, stock_actuel + ?)
            WHERE id = ?
            """,
            (delta, produit_id),
        )

        ligne = connection.execute(
            "SELECT stock_actuel FROM produits WHERE id = ?",
            (produit_id,),
        ).fetchone()

    if ligne is None:
        raise ValueError(f"Produit {produit_id} introuvable.")

    return ligne["stock_actuel"]


def enregistrer_mouvement(mouvement: MouvementStock) -> int:
    with transaction() as connection:
        curseur = connection.execute(
            """
            INSERT INTO mouvements_stock
                (produit_id, type, quantite, motif, date_mouvement)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                mouvement.produit_id,
                mouvement.type,
                mouvement.quantite,
                mouvement.motif,
                datetime.now().isoformat(timespec="seconds"),
            ),
        )

        return curseur.lastrowid


def historique_mouvements(produit_id: int, limite: int = 20) -> list[dict]:
    with lecture() as connection:
        lignes = connection.execute(
            """
            SELECT type, quantite, motif, date_mouvement
            FROM mouvements_stock
            WHERE produit_id = ?
            ORDER BY date_mouvement DESC
            LIMIT ?
            """,
            (produit_id, limite),
        ).fetchall()

    return [dict(ligne) for ligne in lignes]


def creer_demande_reapprovisionnement(
    demande: DemandeReapprovisionnement,
) -> int:
    with transaction() as connection:
        curseur = connection.execute(
            """
            INSERT INTO demandes_reapprovisionnement
                (produit_id, fournisseur_id, quantite,
                 justification, statut, date_creation)
            VALUES (?, ?, ?, ?, 'en_attente', ?)
            """,
            (
                demande.produit_id,
                demande.fournisseur_id,
                demande.quantite,
                demande.justification,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            ),
        )

        return curseur.lastrowid


def lister_demandes(statut: str | None = None) -> list[dict]:
    requete = """
        SELECT
            d.id,
            p.nom AS produit,
            f.nom AS fournisseur,
            d.quantite,
            p.unite,
            d.justification,
            d.statut,
            d.date_creation
        FROM demandes_reapprovisionnement d
        JOIN produits p ON d.produit_id = p.id
        JOIN fournisseurs f ON d.fournisseur_id = f.id
    """

    parametres: tuple = ()

    if statut is not None:
        requete += " WHERE d.statut = ?"
        parametres = (statut,)

    requete += " ORDER BY d.date_creation DESC"

    with lecture() as connection:
        return [
            dict(ligne)
            for ligne in connection.execute(requete, parametres).fetchall()
        ]
