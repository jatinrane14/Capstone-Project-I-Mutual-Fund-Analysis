
import pandas as pd
import sqlite3
from pathlib import Path

# Paths
RAW = Path("data/raw")
PROCESSED = Path("data/processed")

DB_PATH = PROCESSED / "mutual_fund.db"

# Actual input filenames
FUND_FILE = RAW / "1788499983024-b042c300-01_fund_master.csv"
NAV_FILE = PROCESSED / "cleaned_nav_history.csv"
TRANSACTION_FILE = PROCESSED / "cleaned_investor_transactions.csv"
PERFORMANCE_FILE = PROCESSED / "cleaned_scheme_performance.csv"

# Load source datasets
funds = pd.read_csv(FUND_FILE)
nav = pd.read_csv(NAV_FILE)
transactions = pd.read_csv(TRANSACTION_FILE)
performance = pd.read_csv(PERFORMANCE_FILE)

# Normalize dates
nav["date"] = pd.to_datetime(nav["date"])
transactions["transaction_date"] = pd.to_datetime(
    transactions["transaction_date"]
)

# Connect to database
conn = sqlite3.connect(DB_PATH)

try:
    conn.execute("PRAGMA foreign_keys = ON")

    # -----------------------------
    # 1. Load dimension: Fund
    # -----------------------------

    funds.to_sql(
        "dim_fund",
        conn,
        if_exists="append",
        index=False
    )

    print("dim_fund loaded:", len(funds))

    # Create date records from NAV and transactions
    all_dates = pd.concat([
        nav["date"],
        transactions["transaction_date"]
    ]).dropna().drop_duplicates()

    date_df = pd.DataFrame({
        "full_date": all_dates.dt.strftime("%Y-%m-%d")
    })

    date_df["date_key"] = (
        pd.to_datetime(date_df["full_date"]).dt.strftime("%Y%m%d").astype(int)
    )

    dates = pd.to_datetime(date_df["full_date"])

    date_df["day"] = dates.dt.day
    date_df["month"] = dates.dt.month
    date_df["month_name"] = dates.dt.month_name()
    date_df["quarter"] = dates.dt.quarter
    date_df["year"] = dates.dt.year
    date_df["day_name"] = dates.dt.day_name()
    date_df["is_weekend"] = (
        dates.dt.dayofweek >= 5
    ).astype(int)

    date_df.to_sql(
        "dim_date",
        conn,
        if_exists="append",
        index=False
    )

    print("dim_date loaded:", len(date_df))

    # -----------------------------
    # 2. Create lookup dictionaries
    # -----------------------------

    fund_lookup = pd.read_sql_query(
        "SELECT fund_key, amfi_code FROM dim_fund",
        conn
    )

    date_lookup = pd.read_sql_query(
        "SELECT date_key, full_date FROM dim_date",
        conn
    )

    fund_map = dict(zip(
        fund_lookup["amfi_code"],
        fund_lookup["fund_key"]
    ))

    date_map = dict(zip(
        date_lookup["full_date"],
        date_lookup["date_key"]
    ))

    # -----------------------------
    # 3. Load fact_nav
    # -----------------------------

    nav["fund_key"] = nav["amfi_code"].map(fund_map)
    nav["date_key"] = nav["date"].dt.strftime("%Y-%m-%d").map(date_map)

    fact_nav = nav[[
        "fund_key",
        "date_key",
        "nav",
        "is_imputed"
    ]].copy()

    if fact_nav[["fund_key", "date_key"]].isna().any().any():
        raise ValueError("Unmatched fund or date in NAV data")

    fact_nav.to_sql(
        "fact_nav",
        conn,
        if_exists="append",
        index=False
    )

    print("fact_nav loaded:", len(fact_nav))

    # -----------------------------
    # 4. Load fact_transactions
    # -----------------------------

    transactions["fund_key"] = transactions["amfi_code"].map(fund_map)

    transactions["date_key"] = (
        transactions["transaction_date"]
        .dt.strftime("%Y-%m-%d")
        .map(date_map)
    )

    fact_transactions = transactions[[
        "investor_id",
        "fund_key",
        "date_key",
        "transaction_type",
        "amount_inr",
        "state",
        "city",
        "city_tier",
        "age_group",
        "gender",
        "annual_income_lakh",
        "payment_mode",
        "kyc_status"
    ]].copy()

    if fact_transactions[["fund_key", "date_key"]].isna().any().any():
        raise ValueError("Unmatched fund or date in transactions")

    fact_transactions.to_sql(
        "fact_transactions",
        conn,
        if_exists="append",
        index=False
    )

    print("fact_transactions loaded:", len(fact_transactions))

    # -----------------------------
    # 5. Load fact_performance
    # -----------------------------

    performance["fund_key"] = (
        performance["amfi_code"].map(fund_map)
    )

    performance_columns = [
        "fund_key",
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

    fact_performance = performance[
        performance_columns
    ].copy()

    if fact_performance["fund_key"].isna().any():
        raise ValueError("Unmatched fund in performance data")

    fact_performance["risk_grade"] = None

    fact_performance.to_sql(
        "fact_performance",
        conn,
        if_exists="append",
        index=False
    )

    print("fact_performance loaded:", len(fact_performance))

    # -----------------------------
    # 6. Validate database
    # -----------------------------

    print("\n========== DATABASE VALIDATION ==========")

    tables = [
        "dim_fund",
        "dim_date",
        "fact_nav",
        "fact_transactions",
        "fact_performance"
    ]

    for table in tables:
        count = conn.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        print(f"{table}: {count} records")

    violations = conn.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    print("Foreign key violations:", len(violations))

    if violations:
        print(violations)
        raise ValueError("Foreign key validation failed")

    print("\nDatabase loading completed successfully.")

except Exception:
    conn.rollback()
    raise

finally:
    conn.close()
