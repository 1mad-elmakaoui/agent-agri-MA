from dataclasses import dataclass, field


@dataclass
class DemandeEnAttente:
    produit_id: int
    fournisseur_id: int
    produit: str
    fournisseur: str
    quantite: float
    justification: str


@dataclass
class Session:
    """Etat d'une conversation: demande en attente et historique des messages."""

    demande_en_attente: DemandeEnAttente | None = None
    historique: list = field(default_factory=list)

    def deposer(self, demande: DemandeEnAttente) -> None:
        self.demande_en_attente = demande

    def retirer(self) -> DemandeEnAttente | None:
        demande = self.demande_en_attente
        self.demande_en_attente = None
        return demande

    def a_une_demande(self) -> bool:
        return self.demande_en_attente is not None

    def reinitialiser(self) -> None:
        self.demande_en_attente = None
        self.historique = []


# Les outils pydantic-ai sont enregistres avec tool_plain, ils n'ont donc pas
# acces au contexte. On passe par cette session partagee.
session = Session()
