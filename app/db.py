import sqlite3
from contextlib import contextmanager
from pathlib import Path

from app.config import DATABASE_PATH

SCHEMA_PATH = Path(__file__).parent / "schema.sql"


def get_connection() -> sqlite3.Connection:
    """Ouvre une connexion SQLite avec les lignes accessibles par nom."""
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


@contextmanager
def transaction():
    """Connexion qui commit a la sortie, rollback si une exception remonte."""
    connection = get_connection()

    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


@contextmanager
def lecture():
    """Connexion en lecture seule du point de vue de l'appelant."""
    connection = get_connection()

    try:
        yield connection
    finally:
        connection.close()


def initialize_database() -> None:
    """Cree les tables et les index si besoin."""
    schema = SCHEMA_PATH.read_text(encoding="utf-8")

    with transaction() as connection:
        connection.executescript(schema)


def reset_database() -> None:
    """Supprime le fichier de base. Utile en dev et dans les tests."""
    if DATABASE_PATH.exists():
        DATABASE_PATH.unlink()
