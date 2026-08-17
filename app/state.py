from dataclasses import dataclass


@dataclass
class DemandeEnAttente:
    produit_id: int
    fournisseur_id: int
    produit: str
    fournisseur: str
    quantite: float
    justification: str


demande_en_attente: DemandeEnAttente | None = None