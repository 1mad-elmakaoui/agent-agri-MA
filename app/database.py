import sqlite3
from pathlib import Path
from datetime import datetime

DATABASE_PATH = Path(__file__).parent.parent / "data" / "agriculture.db"


def get_connection() -> sqlite3.Connection:
    """Create a connection to the SQLite database."""
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection




def creer_demande_reapprovisionnement(
    demande,
) -> int:
    """
    Crée une demande de réapprovisionnement.
    """

    connection = get_connection()

    date_creation = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    cursor = connection.execute(
        """
        INSERT INTO demandes_reapprovisionnement
        (
            produit_id,
            fournisseur_id,
            quantite,
            statut,
            date_creation
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            demande.produit_id,
            demande.fournisseur_id,
            demande.quantite,
            "en_attente",
            date_creation,
        ),
    )

    connection.commit()

    demande_id = cursor.lastrowid

    connection.close()

    return demande_id


def initialize_database() -> None:
    """Create database tables if they don't already exist."""

    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = get_connection()

    cursor = connection.cursor()

    connection.execute(
    """
    CREATE TABLE IF NOT EXISTS demandes_reapprovisionnement (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        produit TEXT NOT NULL,
        fournisseur TEXT NOT NULL,
        quantite REAL NOT NULL,
        justification TEXT NOT NULL,
        statut TEXT NOT NULL DEFAULT 'en_attente',
        date_creation TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """
)

    cursor.executescript(
        """
        CREATE TABLE IF NOT EXISTS fournisseurs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nom TEXT NOT NULL,
            region TEXT NOT NULL,
            delai_livraison_jours INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS produits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nom TEXT NOT NULL,
            categorie TEXT NOT NULL,
            unite TEXT NOT NULL,
            stock_actuel REAL NOT NULL,
            demande_quotidienne REAL NOT NULL,
            seuil_reapprovisionnement INTEGER NOT NULL,
            fournisseur_id INTEGER NOT NULL,

            FOREIGN KEY (fournisseur_id)
                REFERENCES fournisseurs(id)
        );

        CREATE TABLE IF NOT EXISTS commandes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            produit_id INTEGER NOT NULL,
            fournisseur_id INTEGER NOT NULL,
            quantite REAL NOT NULL,
            date_commande TEXT NOT NULL,
            date_livraison_prevue TEXT NOT NULL,
            statut TEXT NOT NULL,

            FOREIGN KEY (produit_id)
                REFERENCES produits(id),

            FOREIGN KEY (fournisseur_id)
                REFERENCES fournisseurs(id)
        );

        CREATE TABLE IF NOT EXISTS demandes_reapprovisionnement (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            produit_id INTEGER NOT NULL,
            fournisseur_id INTEGER NOT NULL,
            quantite REAL NOT NULL,
            statut TEXT NOT NULL,
            date_creation TEXT NOT NULL,

            FOREIGN KEY (produit_id)
                REFERENCES produits(id),

            FOREIGN KEY (fournisseur_id)
                REFERENCES fournisseurs(id)
        );
        """
    )

    connection.commit()
    connection.close()

