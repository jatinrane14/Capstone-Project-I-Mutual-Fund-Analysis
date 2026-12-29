
import pandas as pd
import numpy as np
from pathlib import Path

# Paths
RAW = Path("data/raw")
PROCESSED = Path("data/processed")

PROCESSED.mkdir(parents=True, exist_ok=True)

INPUT_FILE = RAW / "1788499985420-bb134abf-07_scheme_performance.csv"
OUTPUT_FILE = PROCESSED / "cleaned_scheme_performance.csv"

# Load dataset
df = pd.read_csv(INPUT_FILE)

original_count = len(df)

print("Original records:", original_count)

# 1. Remove duplicate scheme records
duplicate_count = df.duplicated(
    subset=["amfi_code"],
    keep="last"
).sum()

df = df.drop_duplicates(
    subset=["amfi_code"],
    keep="last"
).copy()

# 2. Numeric columns
numeric_columns = [
    "return_1yr_pct",
    "return_3yr_pct",
    "return_5yr_pct",
    "benchmark_3yr_pct",
    "alpha",
    "beta",
    "sharpe_ratio",
    "sortino_ratio",
    "std_dev_ann_pct",
    "max_drawdown_pct",
    "aum_crore",
    "expense_ratio_pct",
    "morningstar_rating"
]

for col in numeric_columns:
    df[col] = pd.to_numeric(
        df[col],
        errors="coerce"
    )

# 3. Validate AMFI codes
df["amfi_code"] = pd.to_numeric(
    df["amfi_code"],
    errors="coerce"
)

df = df.dropna(subset=["amfi_code"])
df["amfi_code"] = df["amfi_code"].astype(int)

# 4. Flag return anomalies
return_columns = [
    "return_1yr_pct",
    "return_3yr_pct",
    "return_5yr_pct",
    "benchmark_3yr_pct"
]

for col in return_columns:
    df[f"{col}_anomaly"] = (
        (df[col] < -100) |
        (df[col] > 200)
    )

# 5. Expense ratio validation
df["expense_ratio_valid"] = (
    df["expense_ratio_pct"].between(0.1, 2.5)
)

# 6. AUM validation
df["aum_valid"] = df["aum_crore"] > 0

# 7. Morningstar rating validation
df["rating_valid"] = df["morningstar_rating"].between(1, 5)

# 8. Beta and standard deviation validation
df["beta_valid"] = df["beta"].notna() & (df["beta"] >= 0)
df["std_dev_valid"] = (
    df["std_dev_ann_pct"].notna() &
    (df["std_dev_ann_pct"] >= 0)
)

# 9. Overall anomaly flag
anomaly_columns = [f"{col}_anomaly" for col in return_columns]

df["has_return_anomaly"] = df[anomaly_columns].any(axis=1)

# 10. Sort records
df = df.sort_values("amfi_code").reset_index(drop=True)

# 11. Save cleaned dataset
df.to_csv(OUTPUT_FILE, index=False)

# 12. Quality report
print("\n========== SCHEME PERFORMANCE REPORT ==========")

print("Original records:", original_count)
print("Cleaned records:", len(df))
print("Duplicate schemes removed:", duplicate_count)

print("\nMissing numeric values:")
print(df[numeric_columns].isna().sum())

print("\nReturn anomalies:")
for col in return_columns:
    print(col, ":", df[f"{col}_anomaly"].sum())

print("\nExpense ratios outside 0.1%-2.5%:",
      (~df["expense_ratio_valid"]).sum())

print("Invalid AUM:", (~df["aum_valid"]).sum())
print("Invalid ratings:", (~df["rating_valid"]).sum())

print("\nSchemes with return anomalies:",
      df["has_return_anomaly"].sum())

print("\nOutput saved:", OUTPUT_FILE)
