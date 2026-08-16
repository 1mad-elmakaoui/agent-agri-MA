from app.database import creer_demande_reapprovisionnement
from app.schemas import DemandeReapprovisionnement


demande = DemandeReapprovisionnement(
    produit_id=3,
    fournisseur_id=4,
    quantite=1775,
)


demande_id = creer_demande_reapprovisionnement(
    demande
)


print(
    f"Demande créée avec succès : #{demande_id}"
)