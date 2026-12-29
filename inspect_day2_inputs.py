
import pandas as pd
from pathlib import Path

RAW = Path("data/raw")

print("=" * 65)
print("DAY 2 - INPUT DATASET INSPECTION")
print("=" * 65)

# Find CSV files in data/raw
csv_files = list(RAW.glob("*.csv"))

if not csv_files:
    print("No CSV files found in data/raw!")
    raise SystemExit

for file in csv_files:
    try:
        df = pd.read_csv(file)

        print(f"\nDataset: {file.name}")
        print("-" * 65)
        print("Shape:", df.shape)
        print("Columns:", df.columns.tolist())

        print("\nData types:")
        print(df.dtypes)

        print("\nFirst 3 records:")
        print(df.head(3).to_string(index=False))

    except Exception as e:
        print(f"Error reading {file.name}: {e}")

print("\nInspection completed.")
