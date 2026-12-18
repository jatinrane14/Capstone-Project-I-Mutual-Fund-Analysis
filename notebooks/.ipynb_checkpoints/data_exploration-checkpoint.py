
import pandas as pd
import os
from pathlib import Path

DATA_DIR = Path("../data/raw")

csv_files = list(DATA_DIR.glob("*.csv"))

print(f"Total CSV files found: {len(csv_files)}")

datasets = {}

for file in csv_files:
    print("\n" + "=" * 70)
    print(f"DATASET: {file.name}")
    print("=" * 70)

    df = pd.read_csv(file)
    datasets[file.stem] = df

    print("\nShape:")
    print(df.shape)

    print("\nData Types:")
    print(df.dtypes)

    print("\nFirst 5 Records:")
    print(df.head())

    print("\nMissing Values:")
    print(df.isnull().sum())

    print("\nDuplicate Rows:")
    print(df.duplicated().sum())
