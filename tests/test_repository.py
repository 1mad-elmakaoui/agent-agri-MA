import sqlite3
from datetime import date, timedelta

import pytest

from app import repository
from app.models import DemandeReapprovisionnement, MouvementStock


def test_produit_introuvable():
    assert repository.obtenir_produit("Kiwi") is None


def test_recherche_partielle(produit):
    produit(nom="Pommes de terre")

    resultats = repository.chercher_produits("terre")

    assert [r["nom"] for r in resultats] == ["Pommes de terre"]


def test_nom_de_produit_unique(produit):
    produit(nom="Tomates")

    with pytest.raises(sqlite3.IntegrityError):
        produit(nom="Tomates")


def test_stock_ne_descend_pas_sous_zero(produit):
    produit_id = produit(stock=100)

    assert repository.ajuster_stock(produit_id, -500) == 0


def test_rafraichir_statuts(fournisseur, produit, commande):
    identifiant = fournisseur()
    produit_id = produit(fournisseur_id=identifiant)
    commande(produit_id, identifiant, dans_jours=-2, statut="en_attente")

    assert repository.rafraichir_statuts_commandes() == 1
    assert repository.rafraichir_statuts_commandes() == 0


def test_commandes_en_cours_filtre_les_livrees(fournisseur, produit, commande):
    identifiant = fournisseur()
    produit_id = produit(fournisseur_id=identifiant)
    commande(produit_id, identifiant, dans_jours=2)
    commande(
        produit_id,
        identifiant,
        dans_jours=-5,
        livree_le=date.today() - timedelta(days=5),
        statut="livree",
    )

    assert len(repository.commandes_en_cours(produit_id)) == 1


def test_creation_et_liste_des_demandes(fournisseur, produit):
    identifiant = fournisseur()
    produit_id = produit(fournisseur_id=identifiant)

    demande_id = repository.creer_demande_reapprovisionnement(
        DemandeReapprovisionnement(
            produit_id=produit_id,
            fournisseur_id=identifiant,
            quantite=1200,
            justification="Stock sous le seuil",
        )
    )

    demandes = repository.lister_demandes("en_attente")

    assert demande_id > 0
    assert demandes[0]["justification"] == "Stock sous le seuil"


def test_demande_quantite_negative_rejetee():
    with pytest.raises(ValueError):
        DemandeReapprovisionnement(produit_id=1, fournisseur_id=1, quantite=-5)


def test_historique_limite(produit):
    produit_id = produit()

    for indice in range(5):
        repository.enregistrer_mouvement(
            MouvementStock(
                produit_id=produit_id,
                type="sortie",
                quantite=10 + indice,
                motif=f"Vente {indice}",
            )
        )

    assert len(repository.historique_mouvements(produit_id, limite=3)) == 3


def test_cle_etrangere_appliquee():
    with pytest.raises(sqlite3.IntegrityError):
        repository.enregistrer_mouvement(
            MouvementStock(produit_id=404, type="entree", quantite=10)
        )
