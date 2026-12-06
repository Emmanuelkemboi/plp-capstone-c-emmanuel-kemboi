
from pathlib import Path

import numpy as np
import pandas as pd


# ==================================================
# AFRICA FOODWATCH - REUSABLE DATA CLEANING PIPELINE
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

RAW_FILE = PROJECT_ROOT / "data" / "raw" / "hvstat_africa_data_v1.2.csv"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
OUTPUT_FILE = PROCESSED_DIR / "harveststat_cleaned.csv"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


def load_data():
    """Load the original HarvestStat Africa dataset."""
    df = pd.read_csv(RAW_FILE, low_memory=False)

    print("Original dataset shape:", df.shape)
    return df


def audit_data(df):
    """Report the six dimensions of data quality."""

    print("\nSIX-DIMENSION DATA QUALITY AUDIT")
    print("=" * 50)

    audit = {
        "Completeness": df.isna().sum().sum(),
        "Uniqueness": df.duplicated().sum(),
        "Validity - negative area": (
            (df["area"] < 0).sum()
            if "area" in df.columns else "Not available"
        ),
        "Validity - negative production": (
            (df["production"] < 0).sum()
            if "production" in df.columns else "Not available"
        ),
        "Validity - negative yield": (
            (df["yield"] < 0).sum()
            if "yield" in df.columns else "Not available"
        ),
        "Consistency - data types": df.dtypes.astype(str).to_dict(),
        "Accuracy": "Not independently verifiable from this dataset alone",
        "Timeliness": (
            f"Harvest years: {df['harvest_year'].min()} "
            f"to {df['harvest_year'].max()}"
            if "harvest_year" in df.columns else "Not available"
        )
    }

    for dimension, result in audit.items():
        print(f"\n{dimension}:")
        print(result)

    return audit


def clean_agricultural_data(df):
    """
    Clean agricultural observations.

    Returns:
        cleaned_df: Processed agricultural dataset.
        cleaning_log: DataFrame documenting each operation.

    Original raw data is never modified.
    """

    cleaned = df.copy()
    log_records = []

    def record(step, affected, details):
        log_records.append({
            "operation": step,
            "affected_records": int(affected),
            "details": details
        })

    # 1. Remove exact duplicate rows
    before = len(cleaned)
    cleaned = cleaned.drop_duplicates().copy()
    removed = before - len(cleaned)

    record(
        "Duplicate removal",
        removed,
        "Removed exact duplicate rows only."
    )

    # 2. Create harvest date from year and month
    required_date_columns = ["harvest_year", "harvest_month"]

    missing_columns = [
        col for col in required_date_columns
        if col not in cleaned.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required date columns: {missing_columns}"
        )

    original_dates = cleaned["harvest_date"].copy()

    cleaned["harvest_date"] = pd.to_datetime(
        dict(
            year=cleaned["harvest_year"],
            month=cleaned["harvest_month"],
            day=1
        ),
        errors="coerce"
    )

    date_changes = (
        original_dates.astype(str)
        != cleaned["harvest_date"].astype(str)
    ).sum()

    record(
        "Harvest date standardisation",
        date_changes,
        "Reconstructed harvest_date using harvest_year and harvest_month. Invalid dates become missing."
    )

    # 3. Create harvest decade
    cleaned["harvest_decade"] = (
        (cleaned["harvest_year"] // 10) * 10
    )

    record(
        "Harvest decade creation",
        cleaned["harvest_decade"].notna().sum(),
        "Created harvest_decade from harvest_year."
    )

    # 4. Create logarithmic features
    # Negative values are excluded from derived log features,
    # but original agricultural measurements are preserved.

    for column in ["area", "production", "yield"]:

        if column not in cleaned.columns:
            continue

        negative_count = (
            (cleaned[column] < 0).sum()
        )

        cleaned[f"{column}_log1p"] = np.log1p(
            cleaned[column].where(cleaned[column] >= 0)
        )

        record(
            f"{column}_log1p creation",
            negative_count,
            f"Created logarithmic feature. Negative {column} values become missing in the derived feature only; original values are preserved."
        )

    # 5. Create regional label
    if "admin_1" in cleaned.columns:

        cleaned["region"] = cleaned["admin_1"]

        record(
            "Regional label creation",
            cleaned["region"].notna().sum(),
            "Copied admin_1 into region. Original administrative field preserved."
        )

    cleaning_log = pd.DataFrame(log_records)

    return cleaned, cleaning_log


def prepare_data(df):
    """
    Backward-compatible interface returning only cleaned data.
    Use clean_agricultural_data() when the cleaning log is required.
    """
    cleaned, _ = clean_agricultural_data(df)
    return cleaned


def save_data(df):
    """Save processed data without modifying the raw CSV."""

    df.to_csv(OUTPUT_FILE, index=False)

    print("\nProcessed dataset saved:", OUTPUT_FILE)


def main():

    df = load_data()

    audit_data(df)

    cleaned, cleaning_log = clean_agricultural_data(df)

    print("\nCLEANING LOG")
    print("=" * 50)
    print(cleaning_log.to_string(index=False))

    print("\nCLEANING VALIDATION")
    print("=" * 50)
    print("Original shape:", df.shape)
    print("Processed shape:", cleaned.shape)
    print("Duplicate rows:", cleaned.duplicated().sum())
    print("Remaining missing values:", cleaned.isna().sum().sum())

    save_data(cleaned)

    log_file = PROCESSED_DIR / "cleaning_log.csv"
    cleaning_log.to_csv(log_file, index=False)

    print("\nCleaning log saved:", log_file)


if __name__ == "__main__":
    main()
