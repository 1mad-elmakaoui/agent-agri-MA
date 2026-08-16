from app.database import get_connection


connection = get_connection()

print("\n=== FOURNISSEURS ===")

rows = connection.execute(
    "SELECT * FROM fournisseurs"
).fetchall()

for row in rows:
    print(dict(row))


print("\n=== PRODUITS ===")

rows = connection.execute(
    "SELECT * FROM produits"
).fetchall()

for row in rows:
    print(dict(row))


print("\n=== COMMANDES ===")

rows = connection.execute(
    "SELECT * FROM commandes"
).fetchall()

for row in rows:
    print(dict(row))


connection.close()