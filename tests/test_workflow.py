import csv

from app import reporting, services, tools


def test_preparation_ne_cree_rien_en_base(fournisseur, produit, vider_session):
    identifiant = fournisseur()
    produit_id = produit(fournisseur_id=identifiant)

    resultat = tools.preparer_demande_reapprovisionnement(
        produit_id=produit_id,
        fournisseur_id=identifiant,
        produit="Tomates",
        fournisseur="AgriMaroc",
        quantite=800,
        justification="Stock bas",
    )

    assert resultat["statut"] == "confirmation_requise"
    assert tools.lister_demandes_reapprovisionnement() == []
    assert vider_session.a_une_demande() is True


def test_confirmation_enregistre_la_demande(fournisseur, produit, vider_session):
    identifiant = fournisseur()
    produit_id = produit(fournisseur_id=identifiant)

    tools.preparer_demande_reapprovisionnement(
        produit_id=produit_id,
        fournisseur_id=identifiant,
        produit="Tomates",
        fournisseur="AgriMaroc",
        quantite=800,
        justification="Stock bas",
    )

    resultat = tools.confirmer_demande_reapprovisionnement()

    assert resultat["succes"] is True
    assert len(tools.lister_demandes_reapprovisionnement()) == 1
    assert vider_session.a_une_demande() is False


def test_confirmation_sans_demande(vider_session):
    resultat = tools.confirmer_demande_reapprovisionnement()

    assert resultat["succes"] is False


def test_double_confirmation_ne_cree_qu_une_demande(
    fournisseur, produit, vider_session
):
    identifiant = fournisseur()
    produit_id = produit(fournisseur_id=identifiant)

    tools.preparer_demande_reapprovisionnement(
        produit_id=produit_id,
        fournisseur_id=identifiant,
        produit="Tomates",
        fournisseur="AgriMaroc",
        quantite=800,
        justification="Stock bas",
    )

    tools.confirmer_demande_reapprovisionnement()
    tools.confirmer_demande_reapprovisionnement()

    assert len(tools.lister_demandes_reapprovisionnement()) == 1


def test_annulation_vide_la_demande(fournisseur, produit, vider_session):
    identifiant = fournisseur()
    produit_id = produit(fournisseur_id=identifiant)

    tools.preparer_demande_reapprovisionnement(
        produit_id=produit_id,
        fournisseur_id=identifiant,
        produit="Tomates",
        fournisseur="AgriMaroc",
        quantite=800,
        justification="Stock bas",
    )

    assert tools.annuler_demande_reapprovisionnement()["succes"] is True
    assert tools.lister_demandes_reapprovisionnement() == []


def test_projection_produit_inconnu():
    assert tools.obtenir_projection_stock("Ananas") is None


def test_projection_expose_les_livraisons(fournisseur, produit, commande):
    identifiant = fournisseur()
    produit_id = produit(nom="Tomates", stock=500, fournisseur_id=identifiant)
    commande(produit_id, identifiant, quantite=900, dans_jours=3)

    projection = tools.obtenir_projection_stock("Tomates", jours=5)

    assert projection["livraisons_attendues"] == [{"dans_jours": 3, "quantite": 900}]
    assert len(projection["projection"]) == 6


def test_tableau_vide():
    assert reporting.tableau_risques([]) == "Aucun produit suivi."


def test_tableau_contient_les_produits(produit):
    produit(nom="Tomates", stock=1000, demande=100)

    rendu = reporting.tableau_risques(services.calculer_risque_stock())

    assert "Tomates" in rendu
    assert "Produit" in rendu


def test_rapport_markdown(fournisseur, produit):
    identifiant = fournisseur(delai=6)
    produit(nom="Tomates", stock=200, demande=100, fournisseur_id=identifiant)

    rapport = reporting.rapport_markdown()

    assert "# Point stocks" in rapport
    assert "Tomates" in rapport
    assert "Aucune commande en retard." in rapport


def test_export_csv(tmp_path, produit):
    produit(nom="Tomates", stock=1000, demande=100)

    chemin = reporting.exporter_risques_csv(tmp_path / "risques.csv")

    with chemin.open(encoding="utf-8") as fichier:
        lignes = list(csv.DictReader(fichier))

    assert lignes[0]["produit"] == "Tomates"
    assert "niveau_risque" in lignes[0]
