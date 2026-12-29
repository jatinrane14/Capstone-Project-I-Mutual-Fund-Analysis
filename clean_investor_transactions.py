
import pandas as pd
import numpy as np
from pathlib import Path

# Paths
RAW = Path("data/raw")
PROCESSED = Path("data/processed")

PROCESSED.mkdir(parents=True, exist_ok=True)

INPUT_FILE = RAW / "1788499980509-304c1255-08_investor_transactions.csv"
OUTPUT_FILE = PROCESSED / "cleaned_investor_transactions.csv"

# 1. Load dataset
df = pd.read_csv(INPUT_FILE)

original_count = len(df)

print("Original records:", original_count)

# 2. Standardize text columns
text_columns = [
    "investor_id",
    "transaction_type",
    "state",
    "city",
    "city_tier",
    "age_group",
    "gender",
    "payment_mode",
    "kyc_status"
]

for col in text_columns:
    df[col] = df[col].astype("string").str.strip()

# 3. Convert transaction date
df["transaction_date"] = pd.to_datetime(
    df["transaction_date"],
    errors="coerce"
)

invalid_dates = df["transaction_date"].isna().sum()

# 4. Standardize transaction types
df["transaction_type"] = (
    df["transaction_type"]
    .str.lower()
    .str.strip()
)

transaction_mapping = {
    "sip": "SIP",
    "lumpsum": "Lumpsum",
    "lump sum": "Lumpsum",
    "redemption": "Redemption"
}

df["transaction_type"] = (
    df["transaction_type"].map(transaction_mapping)
)

invalid_types = df["transaction_type"].isna().sum()

# 5. Validate amount
df["amount_inr"] = pd.to_numeric(
    df["amount_inr"],
    errors="coerce"
)

invalid_amounts = (
    df["amount_inr"].isna() |
    (df["amount_inr"] <= 0)
).sum()

# 6. Standardize KYC status
df["kyc_status"] = (
    df["kyc_status"]
    .str.lower()
    .str.strip()
)

kyc_mapping = {
    "verified": "Verified",
    "pending": "Pending",
    "rejected": "Rejected",
    "not verified": "Not Verified"
}

df["kyc_status"] = df["kyc_status"].map(kyc_mapping)

invalid_kyc = df["kyc_status"].isna().sum()

# 7. Standardize gender
df["gender"] = df["gender"].str.title()

# 8. Validate essential fields
df["amfi_code"] = pd.to_numeric(
    df["amfi_code"],
    errors="coerce"
)

invalid_codes = df["amfi_code"].isna().sum()

# 9. Remove records with invalid essential fields
df = df.dropna(
    subset=[
        "investor_id",
        "transaction_date",
        "amfi_code",
        "transaction_type",
        "amount_inr",
        "kyc_status"
    ]
)

df = df[
    (df["amount_inr"] > 0) &
    (df["amfi_code"] > 0)
].copy()

df["amfi_code"] = df["amfi_code"].astype(int)

# 10. Remove exact duplicate transactions
duplicate_count = df.duplicated().sum()

df = df.drop_duplicates()

# 11. Final sorting
df = df.sort_values(
    ["transaction_date", "investor_id"]
).reset_index(drop=True)

# 12. Validate output
assert df["transaction_date"].notna().all()
assert (df["amount_inr"] > 0).all()
assert df["transaction_type"].isin(
    ["SIP", "Lumpsum", "Redemption"]
).all()
assert df["kyc_status"].isin(
    ["Verified", "Pending", "Rejected", "Not Verified"]
).all()

# 13. Save cleaned dataset
df.to_csv(OUTPUT_FILE, index=False)

# 14. Cleaning report
print("\n========== TRANSACTION CLEANING REPORT ==========")

print("Original records:", original_count)
print("Cleaned records:", len(df))
print("Records removed:", original_count - len(df))

print("Invalid dates:", invalid_dates)
print("Invalid transaction types:", invalid_types)
print("Invalid amounts:", invalid_amounts)
print("Invalid KYC statuses:", invalid_kyc)
print("Invalid AMFI codes:", invalid_codes)
print("Duplicate records removed:", duplicate_count)

print("\nTransaction types:")
print(df["transaction_type"].value_counts())

print("\nKYC status:")
print(df["kyc_status"].value_counts())

print("\nOutput saved:", OUTPUT_FILE)
