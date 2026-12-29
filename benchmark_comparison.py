
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# File paths
RAW = Path("data/raw")
PROCESSED = Path("data/processed")
REPORTS = Path("reports")

REPORTS.mkdir(parents=True, exist_ok=True)

# Load datasets
scorecard = pd.read_csv(
    PROCESSED / "fund_scorecard.csv"
)

nav = pd.read_csv(
    RAW / "1788499983331-4389156d-02_nav_history.csv"
)

nifty50 = pd.read_csv(
    RAW / "nifty100_history.csv"
)

nifty100 = pd.read_csv(
    RAW / "nifty100_history.csv"
)

# Convert dates
nav["date"] = pd.to_datetime(nav["date"])
nifty50["date"] = pd.to_datetime(nifty50["date"], dayfirst=True)
nifty100["date"] = pd.to_datetime(nifty100["date"], dayfirst=True)

# Convert numeric columns
nav["nav"] = pd.to_numeric(nav["nav"], errors="coerce")
nifty50["close"] = pd.to_numeric(nifty50["close"], errors="coerce")
nifty100["close"] = pd.to_numeric(nifty100["close"], errors="coerce")

# Select top 5 funds
top5 = (
    scorecard.dropna(subset=["fund_score"])
    .sort_values("fund_score", ascending=False)
    .head(5)
)

if len(top5) < 5:
    raise ValueError("Fewer than 5 funds have valid composite scores.")

# Prepare comparison dataframe
comparison = None

for _, fund in top5.iterrows():

    code = fund["amfi_code"]
    name = fund["scheme_name"]

    fund_data = nav[nav["amfi_code"] == code][
        ["date", "nav"]
    ].dropna()

    fund_data = fund_data.sort_values("date")
    fund_data = fund_data.drop_duplicates("date")

    if fund_data.empty:
        print(f"Skipping {name}: NAV data unavailable.")
        continue

    fund_data = fund_data.rename(columns={"nav": name})

    if comparison is None:
        comparison = fund_data
    else:
        comparison = comparison.merge(
            fund_data,
            on="date",
            how="inner"
        )

# Prepare benchmark series
nifty50 = (
    nifty50[["date", "close"]]
    .dropna()
    .drop_duplicates("date")
    .rename(columns={"close": "Nifty 50 TRI"})
)

nifty100 = (
    nifty100[["date", "close"]]
    .dropna()
    .drop_duplicates("date")
    .rename(columns={"close": "Nifty 100 TRI"})
)

# Align all series on common trading dates
comparison = comparison.merge(
    nifty50,
    on="date",
    how="inner"
)

comparison = comparison.merge(
    nifty100,
    on="date",
    how="inner"
)

comparison = comparison.sort_values("date").reset_index(drop=True)

if comparison.empty:
    raise ValueError(
        "No common dates found. Check benchmark and NAV date ranges."
    )

# Normalize all series to base 100
value_columns = [col for col in comparison.columns if col != "date"]

for col in value_columns:
    first_value = comparison[col].iloc[0]

    if pd.isna(first_value) or first_value <= 0:
        raise ValueError(f"Invalid starting value for {col}")

    comparison[col] = (comparison[col] / first_value) * 100

# Plot comparison
plt.figure(figsize=(15, 8))

for col in value_columns:
    plt.plot(
        comparison["date"],
        comparison[col],
        label=col,
        linewidth=1.8
    )

plt.title("Top 5 Mutual Funds vs Nifty 50 and Nifty 100 TRI")
plt.xlabel("Date")
plt.ylabel("Growth of ₹100 (Base = 100)")
plt.legend(loc="best", fontsize=8)
plt.grid(True, alpha=0.3)
plt.tight_layout()

# Save chart
output_path = REPORTS / "benchmark_comparison.png"
plt.savefig(output_path, dpi=300, bbox_inches="tight")
plt.show()

print("\nBenchmark comparison completed.")
print("Top funds compared:", len(value_columns) - 2)
print("Common date range:",
      comparison["date"].min().date(),
      "to",
      comparison["date"].max().date())
print("Observations:", len(comparison))
print("Chart saved at:", output_path)
