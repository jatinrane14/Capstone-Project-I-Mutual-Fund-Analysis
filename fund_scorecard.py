
import pandas as pd
import numpy as np
from pathlib import Path

# Project paths
PROCESSED = Path("data/processed")
PROCESSED.mkdir(parents=True, exist_ok=True)

# Load datasets
fund_master = pd.read_csv("data/raw/1788499983024-b042c300-01_fund_master.csv")

cagr = pd.read_csv(PROCESSED / "cagr_analysis.csv")
cagr = pd.read_csv(PROCESSED / "cagr_analysis.csv")

print("\nCAGR CSV columns:")
print(cagr.columns.tolist())

print("\nFirst 5 rows:")
print(cagr.head())
risk = pd.read_csv(PROCESSED / "risk_metrics.csv")
mdd = pd.read_csv(PROCESSED / "maximum_drawdown.csv")
alpha_beta = pd.read_csv("reports/alpha_beta.csv")


# Merge using actual scheme identifier

# Merge CAGR data
df = fund_master.merge(
    cagr[["amfi_code", "CAGR_3Y"]].rename(
        columns={"CAGR_3Y": "cagr_3y_pct"}
    ),
    on="amfi_code",
    how="left"
)

# Merge risk metrics
df = df.merge(
    risk[["amfi_code", "Sharpe_Ratio", "Sortino_Ratio"]].rename(
        columns={
            "Sharpe_Ratio": "sharpe_ratio",
            "Sortino_Ratio": "sortino_ratio"
        }
    ),
    on="amfi_code",
    how="left"
)

# Merge maximum drawdown
df = df.merge(
    mdd[["amfi_code", "max_drawdown"]].rename(
        columns={"max_drawdown": "max_drawdown_pct"}
    ),
    on="amfi_code",
    how="left"
)

# Merge alpha-beta data
df = df.merge(
    alpha_beta[["amfi_code", "alpha_annual_pct"]],
    on="amfi_code",
    how="left"
)

# Check drawdown units and convert decimal values to percentage
if df["max_drawdown_pct"].abs().max() <= 1:
    df["max_drawdown_pct"] *= 100

print("\nAll datasets merged successfully.")
print("Merged dataset shape:", df.shape)


# Convert metrics to numeric
metrics = [
    "cagr_3y_pct",
    "sharpe_ratio",
    "sortino_ratio",
    "alpha_annual_pct",
    "max_drawdown_pct"
]

for col in metrics:
    df[col] = pd.to_numeric(df[col], errors="coerce")

# Percentile scoring: 0 to 100
# Higher values receive higher scores.
def percentile_score(series):
    return series.rank(pct=True) * 100

df["cagr_score"] = percentile_score(df["cagr_3y_pct"])
df["sharpe_score"] = percentile_score(df["sharpe_ratio"])
df["sortino_score"] = percentile_score(df["sortino_ratio"])
df["alpha_score"] = percentile_score(df["alpha_annual_pct"])

# For drawdown, a value closer to zero is better.
df["drawdown_score"] = percentile_score(
    -df["max_drawdown_pct"]
)

# Composite score
weights = {
    "cagr_score": 0.30,
    "sharpe_score": 0.25,
    "sortino_score": 0.20,
    "alpha_score": 0.15,
    "drawdown_score": 0.10
}

# Require all five metrics before assigning a score.
score_columns = list(weights.keys())

df["fund_score"] = (
    df[score_columns]
    .mul(pd.Series(weights))
    .sum(axis=1, min_count=len(score_columns))
)

# Rank funds
df["rank"] = df["fund_score"].rank(
    ascending=False,
    method="min"
)

# Sort results
df = df.sort_values(
    "fund_score",
    ascending=False,
    na_position="last"
)

# Select useful output columns
output_columns = [
    "rank",
    "amfi_code",
    "fund_house",
    "scheme_name",
    "category",
    "sub_category",
    "cagr_3y_pct",
    "sharpe_ratio",
    "sortino_ratio",
    "alpha_annual_pct",
    "max_drawdown_pct",
    "fund_score"
]

scorecard = df[output_columns]

# Save result
scorecard.to_csv(
    PROCESSED / "fund_scorecard.csv",
    index=False
)

print("\nFund Scorecard:")
print(scorecard.head(10).to_string(index=False))

print("\nTotal schemes:", len(scorecard))
print("Schemes with complete scores:", scorecard["fund_score"].notna().sum())

print("\nSaved: data/processed/fund_scorecard.csv")
print("Risk columns:", risk.columns.tolist())
print("MDD columns:", mdd.columns.tolist())
print("Alpha-Beta columns:", alpha_beta.columns.tolist())