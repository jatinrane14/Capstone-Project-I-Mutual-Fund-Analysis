
import sqlite3
from pathlib import Path

DB_DIR = Path("data/processed")
DB_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DB_DIR / "mutual_fund.db"
SCHEMA_PATH = Path("schema.sql")

# Read SQL schema
with open(SCHEMA_PATH, "r", encoding="utf-8") as file:
    schema = file.read()

# Create database
connection = sqlite3.connect(DB_PATH)

try:
    connection.executescript(schema)
    connection.commit()

    print("SQLite database created successfully!")

    # Display tables
    tables = connection.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        ORDER BY name;
    """).fetchall()

    print("\nCreated tables:")

    for table in tables:
        print("-", table[0])

finally:
    connection.close()

print("\nDatabase location:", DB_PATH)
