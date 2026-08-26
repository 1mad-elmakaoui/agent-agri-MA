import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

RACINE = Path(__file__).resolve().parent.parent

DATABASE_PATH = Path(
    os.getenv("DATABASE_PATH", RACINE / "data" / "agriculture.db")
)

LOG_PATH = Path(
    os.getenv("LOG_PATH", RACINE / "logs" / "agent.log")
)


def _nom_modele() -> str:
    valeur = os.getenv("LLM_MODEL", "claude-sonnet-4-5").strip()
    # On accepte aussi la forme "anthropic:modele" utilisee par pydantic-ai.
    if ":" in valeur:
        return valeur.split(":", 1)[1]
    return valeur


MODELE_LLM = _nom_modele()

# Jours de stock qu'on veut garder en plus du delai fournisseur.
MARGE_SECURITE_JOURS = int(os.getenv("MARGE_SECURITE_JOURS", "3"))

# Horizon de la projection de stock.
HORIZON_JOURS = int(os.getenv("HORIZON_JOURS", "14"))
