from app.services import calculer_risque_stock


resultats = calculer_risque_stock()

for resultat in resultats:
    print(resultat)