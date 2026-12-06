
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed" / "harveststat_cleaned.csv"
OUTPUT = ROOT / "reports" / "visual_report.pdf"

df = pd.read_csv(DATA, low_memory=False)

required = {"country", "product", "harvest_year", "production", "yield"}
missing = required - set(df.columns)

if missing:
    raise ValueError(f"Missing required columns: {sorted(missing)}")

with PdfPages(OUTPUT) as pdf:

    # Page 1: Project overview and verified data coverage
    fig = plt.figure(figsize=(11.7, 8.3))
    fig.text(0.08, 0.88, "AFRICA FOODWATCH", fontsize=25, weight="bold")
    fig.text(
        0.08, 0.80,
        "From agricultural data to food security intelligence",
        fontsize=15
    )

    overview = (
        f"Records analysed: {len(df):,}\n"
        f"Countries represented: {df['country'].nunique():,}\n"
        f"Crop types represented: {df['product'].nunique():,}\n"
        f"Earliest harvest year: {df['harvest_year'].min()}\n"
        f"Latest harvest year: {df['harvest_year'].max()}\n\n"
        "Purpose\n"
        "Identify agricultural production patterns and potential areas "
        "for further food-security investigation.\n\n"
        "Interpretation note\n"
        "Recorded agricultural production is not, by itself, a measure "
        "of household food security."
    )

    fig.text(0.08, 0.62, overview, fontsize=14, linespacing=1.6)
    plt.axis("off")
    pdf.savefig(fig, bbox_inches="tight")
    plt.close(fig)

    # Page 2: Recorded production by country
    country = (
        df.groupby("country")["production"]
        .sum()
        .sort_values(ascending=False)
        .head(15)
        .sort_values()
    )

    fig, ax = plt.subplots(figsize=(11.7, 8.3))
    country.plot(kind="barh", ax=ax)
    ax.set_title("Top 15 Countries by Recorded Production")
    ax.set_xlabel("Sum of recorded production")
    ax.set_ylabel("Country")
    fig.tight_layout()
    pdf.savefig(fig)
    plt.close(fig)

    # Page 3: Production trend
    yearly = (
        df.groupby("harvest_year")["production"]
        .sum()
        .reset_index()
        .dropna()
        .sort_values("harvest_year")
    )

    fig, ax = plt.subplots(figsize=(11.7, 8.3))
    ax.plot(yearly["harvest_year"], yearly["production"], marker="o")
    ax.set_title("Recorded Agricultural Production Over Time")
    ax.set_xlabel("Harvest year")
    ax.set_ylabel("Sum of recorded production")
    fig.tight_layout()
    pdf.savefig(fig)
    plt.close(fig)

    # Page 4: Yield distribution
    yields = df["yield"].dropna()

    fig, ax = plt.subplots(figsize=(11.7, 8.3))
    ax.hist(yields, bins=40)
    ax.set_title("Distribution of Recorded Crop Yield")
    ax.set_xlabel("Recorded yield")
    ax.set_ylabel("Number of observations")
    fig.tight_layout()
    pdf.savefig(fig)
    plt.close(fig)

print("Visual report created:", OUTPUT)
