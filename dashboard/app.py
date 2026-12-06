
import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

# --------------------------------------------------
# AFRICA FOODWATCH - DATABASE CONNECTION
# --------------------------------------------------

st.set_page_config(
    page_title="AFRICA FOODWATCH",
    page_icon="🌍",
    layout="wide"
)

DB_PATH = Path(__file__).resolve().parents[1] / "database" / "foodwatch.db"


@st.cache_data
def load_data():
    connection = sqlite3.connect(DB_PATH)

    observations = pd.read_sql_query(
        "SELECT * FROM crop_observations",
        connection
    )

    priorities = pd.read_sql_query(
        "SELECT * FROM agricultural_screening_priorities",
        connection
    )

    connection.close()

    return observations, priorities


if not DB_PATH.exists():
    st.error(f"Database not found: {DB_PATH}")
    st.stop()

df, priorities = load_data()

# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.title("AFRICA FOODWATCH")
st.subheader("From agricultural data to food security intelligence.")

st.markdown("""
An agricultural analytics dashboard examining crop production,
yield patterns and potential agricultural vulnerability signals
across African countries.
""")

st.divider()

# --------------------------------------------------
# SIDEBAR FILTERS
# --------------------------------------------------

st.sidebar.header("Dashboard Filters")

countries = ["All"] + sorted(df["country"].dropna().unique().tolist())
products = ["All"] + sorted(df["product"].dropna().unique().tolist())

selected_country = st.sidebar.selectbox("Select country", countries)
selected_product = st.sidebar.selectbox("Select crop/product", products)

years = sorted(df["harvest_year"].dropna().unique().tolist())
selected_year = st.sidebar.selectbox(
    "Select harvest year",
    ["All"] + years,
    index=0
)

filtered = df.copy()

if selected_country != "All":
    filtered = filtered[filtered["country"] == selected_country]

if selected_product != "All":
    filtered = filtered[filtered["product"] == selected_product]

if selected_year != "All":
    filtered = filtered[filtered["harvest_year"] == selected_year]

# --------------------------------------------------
# KEY PERFORMANCE INDICATORS
# --------------------------------------------------

st.header("Agricultural Overview")

total_records = len(filtered)
total_production = filtered["production"].sum()
total_area = filtered["area"].sum()
average_yield = filtered["yield"].mean()

col1, col2, col3, col4 = st.columns(4)

col1.metric("Crop records", f"{total_records:,}")
col2.metric("Total production", f"{total_production:,.2f}")
col3.metric("Total cultivated area", f"{total_area:,.2f}")
col4.metric(
    "Average recorded yield",
    f"{average_yield:,.2f}" if pd.notna(average_yield) else "N/A"
)

st.caption(
    "Values are calculated from the selected records. "
    "Production, area and yield retain the units used in the source dataset."
)

st.divider()

# --------------------------------------------------
# PRODUCTION TRENDS
# --------------------------------------------------

st.header("1. Agricultural Production Trends")

if not filtered.empty:
    annual = (
        filtered.groupby("harvest_year", as_index=False)
        .agg(production=("production", "sum"))
        .sort_values("harvest_year")
    )

    fig = px.line(
        annual,
        x="harvest_year",
        y="production",
        markers=True,
        title="Recorded Crop Production Over Time"
    )

    fig.update_layout(
        xaxis_title="Harvest year",
        yaxis_title="Total production"
    )

    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("No records match the selected filters.")

# --------------------------------------------------
# COUNTRY AND CROP COMPARISONS
# --------------------------------------------------

st.header("2. Country and Crop Comparisons")

left, right = st.columns(2)

with left:
    country_data = (
        filtered.groupby("country", as_index=False)
        .agg(production=("production", "sum"))
        .sort_values("production", ascending=False)
        .head(15)
    )

    fig_country = px.bar(
        country_data,
        x="production",
        y="country",
        orientation="h",
        title="Top 15 Countries by Recorded Production"
    )

    fig_country.update_layout(yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig_country, use_container_width=True)

with right:
    crop_data = (
        filtered.groupby("product", as_index=False)
        .agg(production=("production", "sum"))
        .sort_values("production", ascending=False)
        .head(15)
    )

    fig_crop = px.bar(
        crop_data,
        x="production",
        y="product",
        orientation="h",
        title="Top 15 Crops by Recorded Production"
    )

    fig_crop.update_layout(yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig_crop, use_container_width=True)

st.divider()

# --------------------------------------------------
# YIELD ANALYSIS
# --------------------------------------------------

st.header("3. Crop Yield Analysis")

yield_data = (
    filtered.groupby("product", as_index=False)
    .agg(average_yield=("yield", "mean"), records=("yield", "count"))
    .dropna()
    .sort_values("average_yield", ascending=False)
    .head(15)
)

if not yield_data.empty:
    fig_yield = px.bar(
        yield_data,
        x="product",
        y="average_yield",
        hover_data=["records"],
        title="Crops with the Highest Average Recorded Yield"
    )

    fig_yield.update_layout(xaxis_title="Crop/product", yaxis_title="Average yield")
    st.plotly_chart(fig_yield, use_container_width=True)
else:
    st.info("No yield data is available for these filters.")

st.divider()

# --------------------------------------------------
# AGRICULTURAL VULNERABILITY SCREENING
# --------------------------------------------------

st.header("4. Agricultural Vulnerability Screening")

st.markdown("""
This section highlights crop and administrative areas with higher
screening scores based on recorded yield trends and variability.
These are investigation priorities, not confirmed food-insecurity cases.
""")

priority_filtered = priorities.copy()

if selected_country != "All":
    priority_filtered = priority_filtered[
        priority_filtered["country"] == selected_country
    ]

if selected_product != "All":
    priority_filtered = priority_filtered[
        priority_filtered["product"] == selected_product
    ]

priority_filtered = priority_filtered.sort_values(
    "screening_priority_score",
    ascending=False
)

if not priority_filtered.empty:
    top_priorities = priority_filtered.head(20)

    fig_priority = px.bar(
        top_priorities,
        x="screening_priority_score",
        y="admin_1",
        color="country",
        hover_data=["product", "yield_change_percent", "yield_cv"],
        orientation="h",
        title="Highest Agricultural Screening Priorities"
    )

    fig_priority.update_layout(yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig_priority, use_container_width=True)

    st.subheader("Priority Records")

    st.dataframe(
        priority_filtered[
            [
                "country",
                "admin_1",
                "product",
                "years_observed",
                "first_year",
                "last_year",
                "yield_change_percent",
                "yield_cv",
                "screening_priority_score"
            ]
        ].head(100),
        use_container_width=True
    )
else:
    st.info("No screening records match the selected filters.")

st.divider()

# --------------------------------------------------
# REGIONAL YIELD TRENDS
# --------------------------------------------------

st.header("5. Regional Yield Trends")

trend_data = priority_filtered.sort_values(
    "yield_trend_slope_per_year",
    ascending=True
)

if not trend_data.empty:
    st.dataframe(
        trend_data[
            [
                "country",
                "admin_1",
                "product",
                "yield_trend_slope_per_year",
                "yield_change_percent",
                "screening_priority_score"
            ]
        ].head(100),
        use_container_width=True
    )

# --------------------------------------------------
# METHODOLOGY AND LIMITATIONS
# --------------------------------------------------

st.divider()

st.header("About This Analysis")

st.markdown("""
**Project:** AFRICA FOODWATCH

**Purpose:** To analyse historical agricultural production and identify
areas and crops that may warrant further investigation or agricultural
resilience support.

**Important limitations:**

- Agricultural production records do not directly measure household food access.
- Production trends alone cannot confirm food shortages or food insecurity.
- Yield changes may be influenced by weather, farming practices, data quality,
  reporting coverage and other factors.
- Screening scores are analytical signals, not definitive risk classifications.
- Further validation should incorporate food prices, climate conditions,
  household surveys, market access, conflict and nutrition indicators.

**Potential users:** Agricultural researchers, development organisations,
food-security analysts and policymakers.
""")

st.caption("AFRICA FOODWATCH | Agricultural data for evidence-informed decisions")
