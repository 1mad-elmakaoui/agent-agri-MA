from datetime import date, datetime, timedelta

from app.db import transaction

FOURNISSEURS = [
    ("AgriMaroc", "Souss-Massa", 4, 500),
    ("Atlas Fruits", "Marrakech-Safi", 5, 1000),
    ("Coopérative Al Amal", "Fès-Meknès", 6, 750),
    ("Atlas Agro", "Marrakech-Safi", 4, 500),
    ("Maroc Fertil", "Casablanca-Settat", 7, 50),
    ("Doukkala Céréales", "Casablanca-Settat", 3, 2000),
    ("Loukkos Primeurs", "Tanger-Tétouan-Al Hoceïma", 5, 800),
]

# nom, categorie, unite, stock, demande/j, seuil, perissable, conservation, fournisseur
PRODUITS = [
    ("Tomates", "Légumes", "kg", 2400, 450, 7, 1, 10, 1),
    ("Oranges", "Fruits", "kg", 6500, 500, 7, 1, 21, 2),
    ("Pommes de terre", "Légumes", "kg", 1200, 425, 7, 0, 90, 4),
    ("Oignons", "Légumes", "kg", 4000, 490, 7, 0, 120, 3),
    ("Olives", "Fruits", "kg", 9000, 400, 10, 0, 180, 3),
    ("Fertilisant NPK", "Intrants agricoles", "sac", 850, 40, 14, 0, None, 5),
    ("Blé tendre", "Céréales", "tonne", 180, 12, 10, 0, 365, 6),
    ("Fraises", "Fruits", "kg", 900, 320, 5, 1, 5, 7),
    ("Courgettes", "Légumes", "kg", 1450, 260, 6, 1, 12, 7),
    ("Semences maraîchères", "Intrants agricoles", "sachet", 320, 15, 20, 0, None, 5),
]


def seed_database() -> None:
    """Remplit la base avec un jeu de données de démonstration."""
    with transaction() as connection:
        deja_rempli = connection.execute(
            "SELECT COUNT(*) FROM fournisseurs"
        ).fetchone()[0]

        if deja_rempli:
            return

        connection.executemany(
            """
            INSERT INTO fournisseurs
                (nom, region, delai_livraison_jours, quantite_min_commande)
            VALUES (?, ?, ?, ?)
            """,
            FOURNISSEURS,
        )

        connection.executemany(
            """
            INSERT INTO produits
                (nom, categorie, unite, stock_actuel, demande_quotidienne,
                 seuil_reapprovisionnement, perissable,
                 duree_conservation_jours, fournisseur_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            PRODUITS,
        )

        aujourdhui = date.today()

        def jour(decalage: int) -> str:
            return (aujourdhui + timedelta(days=decalage)).isoformat()

        # produit, fournisseur, quantite, commande, prevue, reelle, statut
        commandes = [
            (1, 1, 3000, jour(-2), jour(2), None, "en_attente"),
            (2, 2, 5000, jour(-8), jour(-3), None, "en_retard"),
            (3, 4, 4000, jour(-1), jour(3), None, "en_attente"),
            (5, 3, 3000, jour(-9), jour(-2), None, "en_retard"),
            (8, 7, 1200, jour(-3), jour(1), None, "en_attente"),
            (1, 1, 2500, jour(-20), jour(-16), jour(-16), "livree"),
            (2, 2, 4000, jour(-25), jour(-20), jour(-18), "livree"),
            (3, 4, 3500, jour(-18), jour(-14), jour(-14), "livree"),
            (4, 3, 5000, jour(-22), jour(-16), jour(-13), "livree"),
            (5, 3, 6000, jour(-30), jour(-24), jour(-21), "livree"),
            (6, 5, 400, jour(-28), jour(-21), jour(-19), "livree"),
            (7, 6, 120, jour(-15), jour(-12), jour(-12), "livree"),
            (8, 7, 1000, jour(-12), jour(-7), jour(-6), "livree"),
            (9, 7, 1800, jour(-10), jour(-5), jour(-5), "livree"),
        ]

        connection.executemany(
            """
            INSERT INTO commandes
                (produit_id, fournisseur_id, quantite, date_commande,
                 date_livraison_prevue, date_livraison_reelle, statut)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            commandes,
        )

        # Quelques mouvements pour que l'historique ne soit pas vide.
        mouvements = []

        for decalage in range(1, 8):
            horodatage = (
                datetime.now() - timedelta(days=decalage)
            ).isoformat(timespec="seconds")

            for produit_id, quantite in ((1, 450), (2, 500)):
                mouvements.append(
                    (
                        produit_id,
                        "sortie",
                        quantite,
                        "Consommation journalière",
                        horodatage,
                    )
                )

        mouvements.append(
            (
                8,
                "perte",
                140,
                "Rupture de chaîne du froid",
                (datetime.now() - timedelta(days=3)).isoformat(timespec="seconds"),
            )
        )

        connection.executemany(
            """
            INSERT INTO mouvements_stock
                (produit_id, type, quantite, motif, date_mouvement)
            VALUES (?, ?, ?, ?, ?)
            """,
            mouvements,
        )
