# Agent agriculture Maroc

Un agent en ligne de commande qui suit les stocks agricoles, repère les
ruptures avant qu'elles arrivent et prépare des demandes de
réapprovisionnement. Les données vivent dans une base SQLite locale, les
calculs sont faits en Python, et Claude sert d'interface pour poser les
questions en français.

Le point de départ était simple : un responsable logistique veut savoir
"est-ce que je tiens jusqu'à la prochaine livraison de tomates ?" sans
ouvrir un tableur.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env   # puis mettre sa clé API
python main.py init
```

`init` crée les tables et charge un jeu de données de démonstration
(7 fournisseurs, 10 produits, une quinzaine de commandes). Avec `--reset`
il supprime la base existante d'abord.

## Utilisation

Le chat :

```bash
python main.py chat
```

```
Vous > est-ce qu'on risque une rupture sur les fraises ?
Vous > combien commander de pommes de terre ?
Vous > oui je confirme
```

Dans le chat, `/risques`, `/retards`, `/resume`, `/demandes` répondent
directement sans passer par le modèle, et `/oublie` vide l'historique de
conversation. `/aide` liste tout.

Les mêmes analyses sont accessibles sans API, ce qui est pratique pour un
cron ou juste pour débugger :

```bash
python main.py risques --niveau critique
python main.py retards
python main.py fournisseurs
python main.py rapport --sortie data/rapport.md
python main.py export --sortie data/risques.csv
```

Et les deux commandes qui écrivent en base :

```bash
python main.py receptionner 3 --quantite 2800
python main.py sortie Tomates 450 --motif "Livraison Casablanca"
python main.py sortie Fraises 60 --type perte --motif "Invendus"
```

## Comment le risque est calculé

Pour chaque produit :

```
jours_de_stock = stock_actuel / demande_quotidienne
```

Ensuite le stock est projeté jour par jour sur 14 jours, en ajoutant les
livraisons attendues à la date prévue. Le premier jour où le stock passe à
zéro donne le jour de rupture.

Le classement se fait comme ça :

- `critique` : les jours de stock ne couvrent même pas le délai fournisseur
- `eleve` : ils couvrent le délai mais pas la marge de sécurité de 3 jours
- `modere` : une rupture apparaît quand même dans l'horizon
- `faible` : rien ne casse sur 14 jours

Un produit classé critique repasse en `eleve` si une livraison arrive à
temps pour éviter la rupture. Les commandes déjà en retard ne comptent pas
dans la projection : tant qu'elles ne sont pas réceptionnées, on ne sait
pas quand elles arrivent, et les compter reviendrait à se rassurer avec du
stock qui n'existe pas.

La quantité recommandée vise `demande × (délai + marge)`, moins ce qui est
déjà en route, remontée au minimum de commande du fournisseur si elle
tombe en dessous.

La marge et l'horizon se règlent dans `.env` (`MARGE_SECURITE_JOURS`,
`HORIZON_JOURS`).

## Structure

```
app/
  config.py       variables d'environnement
  schema.sql      le schéma, en un seul endroit
  db.py           connexions et transactions
  repository.py   toutes les requêtes SQL
  services.py     les calculs métier
  reporting.py    tableaux, markdown, CSV
  tools.py        les outils exposés à l'agent
  agent.py        le modèle et son prompt
  session.py      demande en attente et historique
  cli.py          les sous-commandes
  seed.py         données de démo
tests/
```

Le SQL est regroupé dans `repository.py` pour que `services.py` reste
testable sans se soucier de la base. Les tests tournent sur une base
temporaire créée par une fixture, il n'y a rien à installer à côté.

## Confirmation avant écriture

L'agent ne crée jamais une demande tout seul. Il appelle d'abord
`preparer_demande_reapprovisionnement`, qui garde la demande en mémoire,
présente le produit, le fournisseur, la quantité et la justification, puis
attend un "oui" explicite. Sans ça, rien n'est écrit.

Quand une demande est en attente, la boucle du chat intercepte "oui" et
"non" avant d'appeler le modèle. Ça évite un aller-retour API pour un mot,
et ça garantit qu'une confirmation est bien traitée comme une confirmation.

Les outils de l'agent sont en lecture seule, à l'exception de ce circuit
de demande. Réceptionner une commande ou sortir du stock passe uniquement
par la CLI. C'est volontaire : ce sont des gestes de saisie, pas des
questions, et je préfère qu'un modèle ne puisse pas modifier un niveau de
stock sur une phrase mal comprise.

## Tests

```bash
pytest -q
ruff check .
```

45 tests, principalement sur le calcul de risque, les projections, les
recommandations et le circuit de confirmation.

## Notes et limites

Les niveaux de risque sont stockés sans accent (`eleve`, `modere`) parce
qu'ils circulent dans du CSV et dans les réponses du modèle. Les libellés
accentués sont ajoutés à l'affichage. Les messages du terminal sont aussi
écrits sans accent, contrairement aux données et au prompt.

Ce qui manque encore :

- la demande quotidienne est une constante par produit, alors qu'elle est
  très saisonnière pour les fruits et légumes. Il faudrait la recalculer
  à partir des mouvements de stock.
- `perissable` et `duree_conservation_jours` sont dans le schéma mais
  n'entrent pas encore dans le calcul de risque. Une rupture n'est pas le
  seul problème : du stock trop vieux en est un aussi.
- une demande de réapprovisionnement confirmée ne devient pas
  automatiquement une commande. `services.planifier_commande` existe mais
  n'est branché nulle part.
- la session est un objet unique en mémoire. Ça suffit pour un seul
  utilisateur dans un terminal, pas pour une API.

---

Imad, [github.com/1mad-elmakaoui](https://github.com/1mad-elmakaoui)
