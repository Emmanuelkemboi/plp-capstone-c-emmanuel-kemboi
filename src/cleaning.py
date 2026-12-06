
from pathlib import Path
import pandas as pd

# AFRICA FOODWATCH - REUSABLE DATA PIPELINE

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
    """Report data quality before processing."""
    print("\nDATA QUALITY AUDIT")
    print("=" * 40)
    print("Missing values:", df.isna().sum().sum())
    print("Duplicate rows:", df.duplicated().sum())


def prepare_data(df):
    """Prepare the dataset using verified notebook transformations."""

    # Remove duplicate rows only if present
    df = df.drop_duplicates().copy()

    # Convert harvest date from year and month
    df["harvest_date"] = pd.to_datetime(
        dict(
            year=df["harvest_year"],
            month=df["harvest_month"],
            day=1
        ),
        errors="coerce"
    )

    # Create decade feature
    df["harvest_decade"] = (
        (df["harvest_year"] // 10) * 10
    )

    # Create logarithmic features, preserving missing values
    for column in ["area", "production", "yield"]:
        df[f"{column}_log1p"] = (
            df[column].where(df[column] >= 0).map(
                lambda value: __import__("numpy").log1p(value)
                if pd.notna(value) else value
            )
        )

    # Use administrative region as the regional label
    df["region"] = df["admin_1"]

    return df


def save_data(df):
    """Save the processed dataset without modifying the raw CSV."""
    df.to_csv(OUTPUT_FILE, index=False)
    print("\nProcessed dataset saved:", OUTPUT_FILE)


def main():
    df = load_data()
    audit_data(df)

    cleaned = prepare_data(df)

    print("\nCLEANING VALIDATION")
    print("=" * 40)
    print("Processed shape:", cleaned.shape)
    print("Duplicate rows:", cleaned.duplicated().sum())
    print("Missing values:", cleaned.isna().sum().sum())

    save_data(cleaned)


if __name__ == "__main__":
    main()
