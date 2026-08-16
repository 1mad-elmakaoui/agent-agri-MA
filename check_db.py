from app.database import get_connection


connection = get_connection()

tables = connection.execute(
    "SELECT name FROM sqlite_master WHERE type='table'"
).fetchall()

print("Tables dans la base de données :")

for table in tables:
    print("-", table["name"])

connection.close()