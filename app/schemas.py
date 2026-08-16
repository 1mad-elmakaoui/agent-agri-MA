from pydantic import BaseModel, Field


class DemandeReapprovisionnement(BaseModel):
    produit_id: int = Field(gt=0)
    fournisseur_id: int = Field(gt=0)
    quantite: float = Field(gt=0)