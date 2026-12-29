
import sqlite3
import pandas as pd
from pathlib import Path

DB_PATH = Path("data/processed/mutual_fund.db")
OUTPUT_PATH = Path("reports/data_dictionary.csv")

# Create reports folder if it does not exist
OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

conn = sqlite3.connect(DB_PATH)

# Get all user-created tables
tables = pd.read_sql_query("""
    SELECT name
    FROM sqlite_master
    WHERE type = 'table'
      AND name NOT LIKE 'sqlite_%'
    ORDER BY name;
""", conn)

dictionary = []

# Descriptions of database tables
table_descriptions = {
    "dim_fund": "Stores mutual fund scheme details.",
    "dim_date": "Stores calendar and date-related information.",
    "fact_nav": "Stores historical NAV records for mutual fund schemes.",
    "fact_transactions": "Stores investor transaction records.",
    "fact_performance": "Stores scheme performance and risk metrics.",
    "fact_aum": "Stores fund-house assets under management data."
}

# Generate column-level documentation
for table in tables["name"]:

    columns = pd.read_sql_query(
        f"PRAGMA table_info('{table}')",
        conn
    )

    for _, column in columns.iterrows():

        dictionary.append({
            "table_name": table,
            "table_description": table_descriptions.get(
                table, "Database table."
            ),
            "column_name": column["name"],
            "data_type": column["type"],
            "is_primary_key": "Yes" if column["pk"] else "No",
            "is_nullable": "No" if column["notnull"] or column["pk"] else "Yes",
            "default_value": column["dflt_value"]
        })

conn.close()

# Save dictionary
df = pd.DataFrame(dictionary)
df.to_csv(OUTPUT_PATH, index=False)

print("Data dictionary generated successfully!")
print(f"Output: {OUTPUT_PATH}")
print("\nDatabase tables:", len(tables))
print("Total documented columns:", len(df))

print("\nData Dictionary Preview:")
print(df.to_string(index=False))
