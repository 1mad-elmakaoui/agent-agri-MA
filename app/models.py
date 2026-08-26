from typing import Literal

from pydantic import BaseModel, Field

TypeMouvement = Literal["entree", "sortie", "perte", "ajustement"]


class DemandeReapprovisionnement(BaseModel):
    produit_id: int = Field(gt=0)
    fournisseur_id: int = Field(gt=0)
    quantite: float = Field(gt=0)
    justification: str = ""


class MouvementStock(BaseModel):
    produit_id: int = Field(gt=0)
    type: TypeMouvement
    quantite: float = Field(gt=0)
    motif: str = ""
