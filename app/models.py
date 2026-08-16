from pydantic import BaseModel, Field


class Produit(BaseModel):
    id: int
    nom: str
    categorie: str
    unite: str
    stock_actuel: float
    demande_quotidienne: float
    seuil_reapprovisionnement: int
    fournisseur_id: int


class Fournisseur(BaseModel):
    id: int
    nom: str
    region: str
    delai_livraison_jours: int


class RisqueStock(BaseModel):
    produit: str
    stock_actuel: float
    demande_quotidienne: float
    jours_de_stock: float
    niveau_risque: str
    recommandation: str


class DemandeReapprovisionnement(BaseModel):
    produit_id: int = Field(gt=0)
    quantite: float = Field(gt=0)


class ResultatReapprovisionnement(BaseModel):
    demande_id: int
    produit: str
    quantite: float
    fournisseur: str
    statut: str