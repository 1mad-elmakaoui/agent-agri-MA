from datetime import date, timedelta

import pytest

from app import repository, services


def test_produit_sans_demande_est_ignore(produit):
    produit(nom="Semences", stock=500, demande=0)

    assert services.calculer_risque_stock() == []


def test_stock_sous_le_delai_est_critique(fournisseur, produit):
    identifiant = fournisseur(delai=6)
    produit(nom="Tomates", stock=300, demande=100, fournisseur_id=identifiant)

    risque = services.calculer_risque_stock()[0]

    assert risque["niveau_risque"] == "critique"
    assert risque["jours_de_stock"] == 3.0


def test_stock_confortable_est_faible(fournisseur, produit):
    identifiant = fournisseur(delai=4)
    produit(nom="Olives", stock=9000, demande=100, fournisseur_id=identifiant)

    risque = services.calculer_risque_stock()[0]

    assert risque["niveau_risque"] == "faible"
    assert risque["jour_rupture"] is None


def test_livraison_en_route_adoucit_le_risque(fournisseur, produit, commande):
    identifiant = fournisseur(delai=6)
    produit_id = produit(
        nom="Oignons", stock=300, demande=100, fournisseur_id=identifiant
    )
    commande(produit_id, identifiant, quantite=5000, dans_jours=1)

    risque = services.calculer_risque_stock()[0]

    assert risque["niveau_risque"] == "eleve"
    assert risque["livraisons_en_cours"] == 1


def test_commande_en_retard_non_comptee_dans_la_projection(
    fournisseur, produit, commande
):
    identifiant = fournisseur(delai=6)
    produit_id = produit(
        nom="Fraises", stock=300, demande=100, fournisseur_id=identifiant
    )
    commande(
        produit_id,
        identifiant,
        quantite=5000,
        dans_jours=-3,
        statut="en_retard",
    )

    risque = services.calculer_risque_stock()[0]

    assert risque["livraisons_en_cours"] == 0
    assert risque["niveau_risque"] == "critique"


def test_resultats_tries_par_urgence(fournisseur, produit):
    identifiant = fournisseur(delai=4)
    produit(nom="Confort", stock=5000, demande=100, fournisseur_id=identifiant)
    produit(nom="Urgent", stock=200, demande=100, fournisseur_id=identifiant)

    risques = services.calculer_risque_stock()

    assert [r["produit"] for r in risques] == ["Urgent", "Confort"]


def test_projection_applique_la_livraison_le_bon_jour():
    projection = services.projeter_stock(
        stock_actuel=100,
        demande_quotidienne=50,
        livraisons=[(2, 300)],
        horizon=4,
    )

    assert [point["stock"] for point in projection] == [100, 50, 300, 250, 200]


def test_projection_detecte_la_rupture():
    projection = services.projeter_stock(
        stock_actuel=100,
        demande_quotidienne=50,
        livraisons=[],
        horizon=5,
    )

    assert services._premier_jour_de_rupture(projection) == 2


def test_recommandation_couvre_delai_plus_marge(fournisseur, produit):
    identifiant = fournisseur(delai=5)
    produit(nom="Tomates", stock=200, demande=100, fournisseur_id=identifiant)

    recommandation = services.calculer_recommandation_reapprovisionnement("Tomates")

    # cible = 100 * (5 + 3) = 800, il reste 200 en stock
    assert recommandation["quantite_a_commander"] == 600


def test_recommandation_deduit_les_commandes_en_cours(
    fournisseur, produit, commande
):
    identifiant = fournisseur(delai=5)
    produit_id = produit(
        nom="Tomates", stock=200, demande=100, fournisseur_id=identifiant
    )
    commande(produit_id, identifiant, quantite=400, dans_jours=2)

    recommandation = services.calculer_recommandation_reapprovisionnement("Tomates")

    assert recommandation["quantite_deja_commandee"] == 400
    assert recommandation["quantite_a_commander"] == 200


def test_recommandation_respecte_le_minimum_fournisseur(fournisseur, produit):
    identifiant = fournisseur(delai=5, minimum=1000)
    produit(nom="Tomates", stock=750, demande=100, fournisseur_id=identifiant)

    recommandation = services.calculer_recommandation_reapprovisionnement("Tomates")

    assert recommandation["quantite_a_commander"] == 1000


def test_recommandation_produit_inconnu():
    assert services.calculer_recommandation_reapprovisionnement("Ananas") is None


def test_recherche_fournisseur_insensible_a_la_casse(produit):
    produit(nom="Tomates")

    assert services.obtenir_fournisseur_produit("tomates") is not None
    assert services.obtenir_fournisseur_produit("TOMATES") is not None


def test_commandes_en_retard(fournisseur, produit, commande):
    identifiant = fournisseur()
    produit_id = produit(fournisseur_id=identifiant)
    commande(produit_id, identifiant, dans_jours=-4)
    commande(produit_id, identifiant, dans_jours=3)

    retards = services.obtenir_commandes_en_retard()

    assert len(retards) == 1
    assert retards[0]["jours_de_retard"] == 4


def test_fiabilite_fournisseur(fournisseur, produit, commande):
    identifiant = fournisseur(nom="Atlas Fruits")
    produit_id = produit(fournisseur_id=identifiant)

    commande(
        produit_id,
        identifiant,
        dans_jours=-10,
        livree_le=date.today() - timedelta(days=10),
        statut="livree",
    )
    commande(
        produit_id,
        identifiant,
        dans_jours=-10,
        livree_le=date.today() - timedelta(days=6),
        statut="livree",
    )

    fiabilite = services.evaluer_fiabilite_fournisseurs()[0]

    assert fiabilite["commandes_livrees"] == 2
    assert fiabilite["livrees_a_temps"] == 1
    assert fiabilite["taux_ponctualite"] == 50.0
    assert fiabilite["retard_moyen_jours"] == 2.0


def test_reception_augmente_le_stock(fournisseur, produit, commande):
    identifiant = fournisseur()
    produit_id = produit(stock=1000, fournisseur_id=identifiant)
    commande_id = commande(produit_id, identifiant, quantite=500)

    resultat = services.receptionner_commande(commande_id)

    assert resultat["succes"] is True
    assert resultat["nouveau_stock"] == 1500
    assert repository.historique_mouvements(produit_id)[0]["type"] == "entree"


def test_reception_partielle_signale_l_ecart(fournisseur, produit, commande):
    identifiant = fournisseur()
    produit_id = produit(stock=1000, fournisseur_id=identifiant)
    commande_id = commande(produit_id, identifiant, quantite=500)

    resultat = services.receptionner_commande(commande_id, quantite_recue=420)

    assert resultat["ecart_quantite"] == -80
    assert resultat["nouveau_stock"] == 1420


def test_double_reception_refusee(fournisseur, produit, commande):
    identifiant = fournisseur()
    produit_id = produit(fournisseur_id=identifiant)
    commande_id = commande(produit_id, identifiant)

    services.receptionner_commande(commande_id)
    resultat = services.receptionner_commande(commande_id)

    assert resultat["succes"] is False


def test_reception_commande_inconnue():
    assert services.receptionner_commande(999)["succes"] is False


def test_sortie_diminue_le_stock(produit):
    produit_id = produit(nom="Tomates", stock=1000)

    resultat = services.enregistrer_sortie("Tomates", 250, motif="Vente")

    assert resultat["nouveau_stock"] == 750
    assert repository.historique_mouvements(produit_id)[0]["motif"] == "Vente"


def test_sortie_superieure_au_stock_refusee(produit):
    produit(nom="Tomates", stock=100)

    resultat = services.enregistrer_sortie("Tomates", 500)

    assert resultat["succes"] is False


@pytest.mark.parametrize("quantite", [0, -10])
def test_sortie_quantite_invalide(produit, quantite):
    produit(nom="Tomates", stock=100)

    assert services.enregistrer_sortie("Tomates", quantite)["succes"] is False


def test_resume_stocks(fournisseur, produit):
    identifiant = fournisseur(delai=6)
    produit(nom="Urgent", stock=100, demande=100, fournisseur_id=identifiant)
    produit(nom="Confort", stock=9000, demande=100, fournisseur_id=identifiant)

    resume = services.resume_stocks()

    assert resume["produits_suivis"] == 2
    assert resume["par_niveau"]["critique"] == 1
