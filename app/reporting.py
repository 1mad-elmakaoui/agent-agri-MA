import csv
from datetime import datetime
from pathlib import Path

from app import services
from app.services import LIBELLES_RISQUE

COLONNES_CSV = [
    "produit",
    "fournisseur",
    "stock_actuel",
    "unite",
    "demande_quotidienne",
    "jours_de_stock",
    "delai_livraison_jours",
    "couverture_jours",
    "jour_rupture",
    "niveau_risque",
    "recommandation",
]


def tableau_risques(risques: list[dict]) -> str:
    """Rend les risques sous forme de tableau aligne pour le terminal."""
    if not risques:
        return "Aucun produit suivi."

    entetes = ("Produit", "Stock", "Jours", "Risque", "Fournisseur")

    lignes = [
        (
            risque["produit"],
            f"{risque['stock_actuel']:.0f} {risque['unite']}",
            f"{risque['jours_de_stock']:.1f}",
            LIBELLES_RISQUE[risque["niveau_risque"]],
            risque["fournisseur"],
        )
        for risque in risques
    ]

    largeurs = [
        max(len(str(ligne[i])) for ligne in (entetes, *lignes))
        for i in range(len(entetes))
    ]

    def formater(ligne) -> str:
        return "  ".join(
            str(valeur).ljust(largeurs[i]) for i, valeur in enumerate(ligne)
        )

    separateur = "  ".join("-" * largeur for largeur in largeurs)

    return "\n".join([formater(entetes), separateur, *map(formater, lignes)])


def rapport_markdown() -> str:
    """Note de synthese sur les stocks, les retards et les fournisseurs."""
    risques = services.calculer_risque_stock()
    retards = services.obtenir_commandes_en_retard()
    fiabilite = services.evaluer_fiabilite_fournisseurs()

    horodatage = datetime.now().strftime("%d/%m/%Y %H:%M")

    morceaux = [
        "# Point stocks",
        "",
        f"Genere le {horodatage}.",
        "",
        "## Risques de rupture",
        "",
        "| Produit | Stock | Jours de stock | Rupture prevue | Risque | Fournisseur |",
        "| --- | --- | --- | --- | --- | --- |",
    ]

    for risque in risques:
        rupture = (
            f"J+{risque['jour_rupture']}"
            if risque["jour_rupture"] is not None
            else "hors horizon"
        )

        morceaux.append(
            "| {produit} | {stock:.0f} {unite} | {jours:.1f} | {rupture} "
            "| {niveau} | {fournisseur} |".format(
                produit=risque["produit"],
                stock=risque["stock_actuel"],
                unite=risque["unite"],
                jours=risque["jours_de_stock"],
                rupture=rupture,
                niveau=LIBELLES_RISQUE[risque["niveau_risque"]],
                fournisseur=risque["fournisseur"],
            )
        )

    morceaux += ["", "## Commandes en retard", ""]

    if retards:
        for commande in retards:
            morceaux.append(
                "- Commande #{id} ({produit}, {quantite:.0f} {unite}) "
                "chez {fournisseur}: {jours} jours de retard.".format(
                    id=commande["id"],
                    produit=commande["produit"],
                    quantite=commande["quantite"],
                    unite=commande["unite"],
                    fournisseur=commande["fournisseur"],
                    jours=commande["jours_de_retard"],
                )
            )
    else:
        morceaux.append("Aucune commande en retard.")

    morceaux += ["", "## Ponctualite fournisseurs", ""]

    if fiabilite:
        for ligne in fiabilite:
            total = ligne["commandes_livrees"]

            morceaux.append(
                "- {fournisseur} ({region}): {taux:.1f}% a temps sur "
                "{total} livraison{s}, retard moyen {retard:.1f} j.".format(
                    fournisseur=ligne["fournisseur"],
                    region=ligne["region"],
                    taux=ligne["taux_ponctualite"],
                    total=total,
                    s="s" if total > 1 else "",
                    retard=ligne["retard_moyen_jours"],
                )
            )
    else:
        morceaux.append("Pas encore assez de livraisons receptionnees.")

    return "\n".join(morceaux) + "\n"


def exporter_risques_csv(chemin: Path) -> Path:
    """Ecrit l'analyse de risque dans un CSV et renvoie le chemin du fichier."""
    risques = services.calculer_risque_stock()

    chemin.parent.mkdir(parents=True, exist_ok=True)

    with chemin.open("w", newline="", encoding="utf-8") as fichier:
        writer = csv.DictWriter(
            fichier,
            fieldnames=COLONNES_CSV,
            extrasaction="ignore",
        )
        writer.writeheader()
        writer.writerows(risques)

    return chemin
