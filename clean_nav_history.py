
import pandas as pd
import numpy as np
from pathlib import Path

# Paths
RAW = Path("data/raw")
PROCESSED = Path("data/processed")
PROCESSED.mkdir(parents=True, exist_ok=True)

INPUT_FILE = RAW / "1788499983331-4389156d-02_nav_history.csv"
OUTPUT_FILE = PROCESSED / "cleaned_nav_history.csv"

# 1. Load dataset
df = pd.read_csv(INPUT_FILE)

print("Original records:", len(df))

# 2. Convert columns
df["date"] = pd.to_datetime(df["date"], errors="coerce")
df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
df["amfi_code"] = pd.to_numeric(
    df["amfi_code"], errors="coerce"
)

# 3. Remove invalid dates and scheme codes
invalid_date_count = df["date"].isna().sum()
invalid_code_count = df["amfi_code"].isna().sum()

df = df.dropna(subset=["date", "amfi_code"])
df["amfi_code"] = df["amfi_code"].astype(int)

# 4. Remove invalid NAV values
invalid_nav_count = (
    df["nav"].isna() | (df["nav"] <= 0)
).sum()

df.loc[df["nav"] <= 0, "nav"] = np.nan

# 5. Sort records
df = df.sort_values(
    ["amfi_code", "date"]
).reset_index(drop=True)

# 6. Check duplicate scheme-date records
duplicate_count = df.duplicated(
    subset=["amfi_code", "date"],
    keep="last"
).sum()

# Keep the last record for each scheme and date
df = df.drop_duplicates(
    subset=["amfi_code", "date"],
    keep="last"
)

# 7. Forward-fill missing NAV values
cleaned_groups = []

for code, group in df.groupby("amfi_code"):

    group = group.sort_values("date").copy()

    # Remove invalid NAV rows before filling.
    # Missing NAVs between valid observations will be filled.
    group = group.dropna(subset=["nav"])

    if group.empty:
        continue

    # Create a daily calendar between first and last observation
    full_dates = pd.date_range(
        start=group["date"].min(),
        end=group["date"].max(),
        freq="D"
    )

    group = group.set_index("date").reindex(full_dates)

    # Restore scheme code
    group["amfi_code"] = code

    # Identify rows introduced by the calendar
    group["is_imputed"] = group["nav"].isna()

    # Forward-fill NAV for missing dates
    group["nav"] = group["nav"].ffill()

    group.index.name = "date"

    cleaned_groups.append(group.reset_index())

# 8. Combine all schemes
cleaned = pd.concat(
    cleaned_groups,
    ignore_index=True
)

# 9. Final validation
assert cleaned["nav"].notna().all(), "Missing NAV values remain!"
assert (cleaned["nav"] > 0).all(), "Non-positive NAV found!"
assert not cleaned.duplicated(
    subset=["amfi_code", "date"]
).any(), "Duplicate scheme-date records found!"

cleaned = cleaned.sort_values(
    ["amfi_code", "date"]
).reset_index(drop=True)

# 10. Save cleaned dataset
cleaned.to_csv(OUTPUT_FILE, index=False)

# 11. Print quality report
print("\n========== NAV CLEANING REPORT ==========")
print("Original records:", len(pd.read_csv(INPUT_FILE)))
print("Cleaned records:", len(cleaned))
print("Invalid dates:", invalid_date_count)
print("Invalid scheme codes:", invalid_code_count)
print("Invalid NAV records:", invalid_nav_count)
print("Duplicate records removed:", duplicate_count)
print("Forward-filled records:", cleaned["is_imputed"].sum())
print("Unique schemes:", cleaned["amfi_code"].nunique())
print("Missing NAV after cleaning:", cleaned["nav"].isna().sum())
print("NAV <= 0 after cleaning:", (cleaned["nav"] <= 0).sum())

print("\nDate range:")
print(cleaned["date"].min(), "to", cleaned["date"].max())

print("\nOutput saved:", OUTPUT_FILE)
