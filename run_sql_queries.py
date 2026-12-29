import sqlite3
import pandas as pd
from pathlib import Path

DB_PATH = Path("data/processed/mutual_fund.db")
SQL_FILE = Path("analytical_queries.sql")

conn = sqlite3.connect(DB_PATH)

sql_text = SQL_FILE.read_text(encoding="utf-8")

queries = [
    query.strip()
    for query in sql_text.split(";")
    if query.strip()
]

for i, query in enumerate(queries, start=1):
    print("\n" + "=" * 70)
    print(f"QUERY {i}")
    print("=" * 70)

    try:
        result = pd.read_sql_query(query, conn)
        print(result.to_string(index=False))
        print(f"\nRows returned: {len(result)}")

    except Exception as e:
        print(f"Error: {e}")

conn.close()