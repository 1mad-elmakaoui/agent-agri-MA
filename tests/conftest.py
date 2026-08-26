from datetime import date, timedelta

import pytest

from app import config, db


@pytest.fixture(autouse=True)
def base_temporaire(tmp_path, monkeypatch):
    """Chaque test travaille sur sa propre base SQLite."""
    chemin = tmp_path / "test.db"

    monkeypatch.setattr(config, "DATABASE_PATH", chemin)
    monkeypatch.setattr(db, "DATABASE_PATH", chemin)

    db.initialize_database()

    yield chemin


@pytest.fixture
def fournisseur():
    def creer(nom="AgriMaroc", delai=4, minimum=0):
        with db.transaction() as connection:
            curseur = connection.execute(
                """
                INSERT INTO fournisseurs
                    (nom, region, delai_livraison_jours, quantite_min_commande)
                VALUES (?, 'Souss-Massa', ?, ?)
                """,
                (nom, delai, minimum),
            )
            return curseur.lastrowid

    return creer


@pytest.fixture
def produit(fournisseur):
    def creer(
        nom="Tomates",
        stock=1000.0,
        demande=100.0,
        fournisseur_id=None,
        unite="kg",
    ):
        identifiant = fournisseur_id or fournisseur()

        with db.transaction() as connection:
            curseur = connection.execute(
                """
                INSERT INTO produits
                    (nom, categorie, unite, stock_actuel, demande_quotidienne,
                     seuil_reapprovisionnement, fournisseur_id)
                VALUES (?, 'Légumes', ?, ?, ?, 7, ?)
                """,
                (nom, unite, stock, demande, identifiant),
            )
            return curseur.lastrowid

    return creer


@pytest.fixture
def commande():
    def creer(
        produit_id,
        fournisseur_id,
        quantite=500.0,
        dans_jours=2,
        statut="en_attente",
        livree_le=None,
    ):
        prevue = date.today() + timedelta(days=dans_jours)

        with db.transaction() as connection:
            curseur = connection.execute(
                """
                INSERT INTO commandes
                    (produit_id, fournisseur_id, quantite, date_commande,
                     date_livraison_prevue, date_livraison_reelle, statut)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    produit_id,
                    fournisseur_id,
                    quantite,
                    date.today().isoformat(),
                    prevue.isoformat(),
                    livree_le.isoformat() if livree_le else None,
                    statut,
                ),
            )
            return curseur.lastrowid

    return creer


@pytest.fixture
def vider_session():
    from app.session import session

    session.reinitialiser()
    yield session
    session.reinitialiser()
