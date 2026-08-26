import argparse
import asyncio
import logging
from pathlib import Path

from app import reporting, repository, services
from app.config import HORIZON_JOURS, LOG_PATH
from app.db import initialize_database, reset_database
from app.seed import seed_database
from app.session import session

CONFIRMATIONS = {"oui", "confirme", "je confirme", "oui je confirme", "ok"}
REFUS = {"non", "annule", "annuler", "laisse tomber"}

AIDE_CHAT = """
Commandes disponibles dans le chat :

  /risques      analyse des risques de rupture
  /retards      commandes en retard
  /resume       compteurs du jour
  /demandes     demandes de reapprovisionnement en attente
  /oublie       vide l'historique de la conversation
  /aide         affiche ce message
  quit          quitte
"""


def configurer_logs() -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        filename=LOG_PATH,
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


def commande_init(args: argparse.Namespace) -> None:
    if args.reset:
        reset_database()
        print("Base supprimee.")

    initialize_database()
    seed_database()

    print("Base de donnees prete.")


def commande_risques(args: argparse.Namespace) -> None:
    risques = services.calculer_risque_stock(horizon=args.horizon)

    if args.niveau:
        risques = [r for r in risques if r["niveau_risque"] == args.niveau]

    print(reporting.tableau_risques(risques))


def commande_retards(_: argparse.Namespace) -> None:
    retards = services.obtenir_commandes_en_retard()

    if not retards:
        print("Aucune commande en retard.")
        return

    for commande in retards:
        print(
            f"#{commande['id']:<4} {commande['produit']:<18} "
            f"{commande['quantite']:>8.0f} {commande['unite']:<6} "
            f"{commande['fournisseur']:<22} "
            f"{commande['jours_de_retard']} j de retard"
        )


def commande_fournisseurs(_: argparse.Namespace) -> None:
    fiabilite = services.evaluer_fiabilite_fournisseurs()

    if not fiabilite:
        print("Pas encore de livraisons receptionnees.")
        return

    for ligne in fiabilite:
        print(
            f"{ligne['fournisseur']:<22} {ligne['taux_ponctualite']:>5.1f}% "
            f"a temps ({ligne['livrees_a_temps']}/{ligne['commandes_livrees']}), "
            f"retard moyen {ligne['retard_moyen_jours']} j"
        )


def commande_receptionner(args: argparse.Namespace) -> None:
    resultat = services.receptionner_commande(args.commande_id, args.quantite)

    if not resultat["succes"]:
        print(resultat["message"])
        return

    print(
        f"Commande #{resultat['commande_id']} receptionnee : "
        f"{resultat['quantite_recue']:.0f} {resultat['unite']} de "
        f"{resultat['produit']}. Stock : {resultat['nouveau_stock']:.0f}."
    )

    if resultat["ecart_quantite"]:
        print(f"Ecart avec la quantite commandee : {resultat['ecart_quantite']:+.0f}")


def commande_sortie(args: argparse.Namespace) -> None:
    resultat = services.enregistrer_sortie(
        nom_produit=args.produit,
        quantite=args.quantite,
        motif=args.motif,
        type_mouvement=args.type,
    )

    if not resultat["succes"]:
        print(resultat["message"])
        return

    print(
        f"{resultat['quantite']:.0f} {resultat['unite']} retires de "
        f"{resultat['produit']}. Stock : {resultat['nouveau_stock']:.0f}."
    )


def commande_demandes(args: argparse.Namespace) -> None:
    demandes = repository.lister_demandes(args.statut)

    if not demandes:
        print("Aucune demande.")
        return

    for demande in demandes:
        print(
            f"#{demande['id']:<4} {demande['produit']:<18} "
            f"{demande['quantite']:>8.0f} {demande['unite']:<6} "
            f"{demande['fournisseur']:<22} {demande['date_creation']}"
        )


def commande_rapport(args: argparse.Namespace) -> None:
    rapport = reporting.rapport_markdown()

    if args.sortie:
        chemin = Path(args.sortie)
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_text(rapport, encoding="utf-8")
        print(f"Rapport ecrit dans {chemin}")
    else:
        print(rapport)


def commande_export(args: argparse.Namespace) -> None:
    chemin = reporting.exporter_risques_csv(Path(args.sortie))
    print(f"Export CSV : {chemin}")


def _afficher_resume() -> None:
    resume = services.resume_stocks()
    niveaux = resume["par_niveau"]

    print(
        f"{resume['produits_suivis']} produits suivis | "
        f"critique {niveaux['critique']}, eleve {niveaux['eleve']}, "
        f"modere {niveaux['modere']}, faible {niveaux['faible']} | "
        f"{resume['commandes_en_retard']} commandes en retard | "
        f"{resume['demandes_en_attente']} demandes en attente"
    )


def _traiter_commande_chat(entree: str) -> bool:
    """Traite les commandes en /. Renvoie True si l'entree a ete consommee."""
    if not entree.startswith("/"):
        return False

    commande = entree[1:].strip().lower()

    if commande in {"aide", "help", "?"}:
        print(AIDE_CHAT)
    elif commande == "risques":
        print(reporting.tableau_risques(services.calculer_risque_stock()))
    elif commande == "retards":
        commande_retards(argparse.Namespace())
    elif commande == "resume":
        _afficher_resume()
    elif commande == "demandes":
        commande_demandes(argparse.Namespace(statut="en_attente"))
    elif commande == "oublie":
        session.reinitialiser()
        print("Historique vide.")
    else:
        print(f"Commande inconnue : /{commande}. Tape /aide.")

    return True


async def _boucle_chat() -> None:
    from app.agent import agent
    from app.tools import (
        annuler_demande_reapprovisionnement,
        confirmer_demande_reapprovisionnement,
    )

    print("=== Agent Agriculture Maroc ===")
    _afficher_resume()
    print("Tape /aide pour les commandes, 'quit' pour sortir.\n")

    while True:
        try:
            question = input("Vous > ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not question:
            continue

        if question.lower() in {"quit", "exit", "q"}:
            break

        if _traiter_commande_chat(question):
            print()
            continue

        # Raccourci: si une demande attend, on gere oui/non sans passer par le
        # modele. Ca evite un aller-retour API pour un simple "oui".
        reponse = question.lower()

        if session.a_une_demande() and reponse in CONFIRMATIONS:
            resultat = confirmer_demande_reapprovisionnement()

            if resultat["succes"]:
                print(
                    f"\nAgent > Demande #{resultat['demande_id']} creee pour "
                    f"{resultat['quantite']:.0f} de {resultat['produit']} "
                    f"chez {resultat['fournisseur']}.\n"
                )
            else:
                print(f"\nAgent > {resultat['message']}\n")

            continue

        if session.a_une_demande() and reponse in REFUS:
            resultat = annuler_demande_reapprovisionnement()
            print(f"\nAgent > {resultat['message']}\n")
            continue

        try:
            resultat = await agent.run(question, message_history=session.historique)
        except Exception as erreur:
            logging.exception("Echec de l'appel a l'agent")
            print(f"\nAgent > Erreur pendant l'appel au modele : {erreur}\n")
            continue

        session.historique = resultat.all_messages()

        print("\nAgent >", resultat.output)
        print()


def commande_chat(_: argparse.Namespace) -> None:
    asyncio.run(_boucle_chat())


def construire_parseur() -> argparse.ArgumentParser:
    parseur = argparse.ArgumentParser(
        prog="agri",
        description="Agent de suivi de la chaine d'approvisionnement agricole.",
    )

    sous = parseur.add_subparsers(dest="commande", required=True)

    p_init = sous.add_parser("init", help="cree la base et charge les donnees")
    p_init.add_argument(
        "--reset",
        action="store_true",
        help="supprime la base existante avant de la recreer",
    )
    p_init.set_defaults(func=commande_init)

    p_chat = sous.add_parser("chat", help="lance la conversation avec l'agent")
    p_chat.set_defaults(func=commande_chat)

    p_risques = sous.add_parser("risques", help="analyse des risques de rupture")
    p_risques.add_argument("--horizon", type=int, default=HORIZON_JOURS)
    p_risques.add_argument(
        "--niveau",
        choices=["critique", "eleve", "modere", "faible"],
    )
    p_risques.set_defaults(func=commande_risques)

    p_retards = sous.add_parser("retards", help="commandes en retard")
    p_retards.set_defaults(func=commande_retards)

    p_fourn = sous.add_parser("fournisseurs", help="ponctualite des fournisseurs")
    p_fourn.set_defaults(func=commande_fournisseurs)

    p_recep = sous.add_parser("receptionner", help="receptionne une commande")
    p_recep.add_argument("commande_id", type=int)
    p_recep.add_argument(
        "--quantite",
        type=float,
        help="quantite reellement recue si elle differe de la commande",
    )
    p_recep.set_defaults(func=commande_receptionner)

    p_sortie = sous.add_parser("sortie", help="enregistre une sortie de stock")
    p_sortie.add_argument("produit")
    p_sortie.add_argument("quantite", type=float)
    p_sortie.add_argument("--motif", default="")
    p_sortie.add_argument(
        "--type",
        choices=["sortie", "perte", "ajustement"],
        default="sortie",
    )
    p_sortie.set_defaults(func=commande_sortie)

    p_demandes = sous.add_parser("demandes", help="demandes de reapprovisionnement")
    p_demandes.add_argument("--statut", default="en_attente")
    p_demandes.set_defaults(func=commande_demandes)

    p_rapport = sous.add_parser("rapport", help="note de synthese en markdown")
    p_rapport.add_argument("--sortie", help="fichier de destination")
    p_rapport.set_defaults(func=commande_rapport)

    p_export = sous.add_parser("export", help="export CSV des risques")
    p_export.add_argument("--sortie", default="data/risques.csv")
    p_export.set_defaults(func=commande_export)

    return parseur


def main(argv: list[str] | None = None) -> None:
    configurer_logs()

    parseur = construire_parseur()
    args = parseur.parse_args(argv)

    args.func(args)
