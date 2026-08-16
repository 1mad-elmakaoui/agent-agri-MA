from app.database import initialize_database
from app.seed import seed_database


initialize_database()
seed_database()

print("Base de données initialisée avec succès.")