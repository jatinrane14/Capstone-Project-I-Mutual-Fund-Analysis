
import requests
import pandas as pd
from pathlib import Path
import json

# Project directories
RAW_DIR = Path("data/raw")
RAW_DIR.mkdir(parents=True, exist_ok=True)

# Mutual fund schemes
SCHEMES = {
    "SBI Bluechip": "119551",
    "ICICI Bluechip": "120503",
    "Nippon Large Cap": "118632",
    "Axis Bluechip": "119092",
    "Kotak Bluechip": "120841"
}

def fetch_nav(fund_name, scheme_code):

    url = f"https://api.mfapi.in/mf/{scheme_code}"

    print(f"\nFetching {fund_name}...")

    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()

        result = response.json()

        # Save original JSON response
        json_path = RAW_DIR / f"{fund_name}.json"

        with open(json_path, "w", encoding="utf-8") as file:
            json.dump(result, file, indent=4)

        # Extract NAV history
        df = pd.DataFrame(result["data"])

        if df.empty:
            print("No NAV records found.")
            return

        df["date"] = pd.to_datetime(
            df["date"], format="%d-%m-%Y", errors="coerce"
        )

        df["nav"] = pd.to_numeric(df["nav"], errors="coerce")

        df["scheme_code"] = scheme_code
        df["fund_name"] = fund_name

        # Save CSV
        csv_path = RAW_DIR / f"{fund_name}.csv"
        df.to_csv(csv_path, index=False)

        print("Scheme:", result["meta"]["scheme_name"])
        print("Records:", len(df))
        print("Saved:", csv_path)

    except requests.exceptions.RequestException as e:
        print(f"API request failed: {e}")

    except (ValueError, KeyError) as e:
        print(f"Data processing failed: {e}")


if __name__ == "__main__":

    for name, code in SCHEMES.items():
        fetch_nav(name, code)

    print("\nNAV DATA INGESTION COMPLETED")
