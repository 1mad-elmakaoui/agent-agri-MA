from datetime import date, timedelta

from app.database import get_connection


def seed_database() -> None:
    connection = get_connection()
    cursor = connection.cursor()

    
    cursor.execute("SELECT COUNT(*) FROM fournisseurs")

    if cursor.fetchone()[0] > 0:
        connection.close()
        return

    fournisseurs = [
        ("AgriMaroc", "Souss-Massa", 4),
        ("Atlas Fruits", "Marrakech-Safi", 5),
        ("Coopérative Al Amal", "Fès-Meknès", 6),
        ("Atlas Agro", "Marrakech-Safi", 4),
        ("Maroc Fertil", "Casablanca-Settat", 7),
    ]

    cursor.executemany(
        """
        INSERT INTO fournisseurs
        (nom, region, delai_livraison_jours)
        VALUES (?, ?, ?)
        """,
        fournisseurs,
    )

    produits = [
        ("Tomates", "Légumes", "kg", 2400, 450, 7, 1),
        ("Oranges", "Fruits", "kg", 6500, 500, 7, 2),
        ("Pommes de terre", "Légumes", "kg", 1200, 425, 7, 4),
        ("Oignons", "Légumes", "kg", 4000, 490, 7, 3),
        ("Olives", "Fruits", "kg", 9000, 400, 10, 3),
        ("Fertilisant NPK", "Intrants agricoles", "sac", 850, 40, 14, 5),
    ]

    cursor.executemany(
        """
        INSERT INTO produits
        (
            nom,
            categorie,
            unite,
            stock_actuel,
            demande_quotidienne,
            seuil_reapprovisionnement,
            fournisseur_id
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        produits,
    )

    today = date.today()

    commandes = [
        (
            1,
            1,
            3000,
            today.isoformat(),
            (today + timedelta(days=4)).isoformat(),
            "en_attente",
        ),
        (
            2,
            2,
            5000,
            today.isoformat(),
            (today - timedelta(days=3)).isoformat(),
            "en_retard",
        ),
        (
            3,
            4,
            4000,
            today.isoformat(),
            (today + timedelta(days=4)).isoformat(),
            "en_attente",
        ),
        (
            5,
            3,
            3000,
            today.isoformat(),
            (today - timedelta(days=2)).isoformat(),
            "en_retard",
        ),
    ]

    cursor.executemany(
        """
        INSERT INTO commandes
        (
            produit_id,
            fournisseur_id,
            quantite,
            date_commande,
            date_livraison_prevue,
            statut
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        commandes,
    )

    connection.commit()
    connection.close()