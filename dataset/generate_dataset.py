"""
EcoCity AI - Reproducible Synthetic Dataset Generator
=====================================================
Generates documented SYNTHETIC datasets for capstone demonstration:
1. waste_management_raw.csv   - Transaction-level waste collection records
   with realistic physical attributes and intentional data quality issues
   (missing values, duplicate rows, inconsistent casing, invalid quantities)
   to demonstrate the Pandas & PySpark ETL pipelines.
2. zone_waste_monthly.csv     - Zone-level monthly aggregated dataset for
   Random Forest Regression (waste generation prediction) and K-Means
   Clustering (High/Medium/Low waste zone segmentation).
3. sample_upload.csv          - Compact dirty CSV for live UI ETL upload demos.

NOTE: All generated records are SYNTHETIC and seeded for reproducibility.
"""

from __future__ import annotations

import os
from datetime import datetime, timedelta
import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))

CATEGORIES = [
    "Plastic",
    "Paper",
    "Metal",
    "Glass",
    "Organic",
    "Electronic",
    "General Waste",
]

# Realistic physical & collection feature profiles per waste category
# (moisture_pct, density_kg_m3, contamination_pct, calorific_mj, recyclable_score, unit_weight_kg)
CATEGORY_PROFILES = {
    "Plastic": {
        "moisture": (6.0, 3.0),
        "density": (95.0, 22.0),
        "contamination": (14.0, 7.0),
        "calorific": (34.0, 4.5),
        "recyclable_score": (78.0, 10.0),
        "unit_weight": (18.0, 8.0),
        "qty_range": (25, 380),
        "recycled_prob": 0.62,
        "weight_prob": 0.17,
    },
    "Paper": {
        "moisture": (12.0, 4.0),
        "density": (165.0, 30.0),
        "contamination": (10.0, 5.0),
        "calorific": (15.5, 2.0),
        "recyclable_score": (85.0, 8.0),
        "unit_weight": (22.0, 9.0),
        "qty_range": (30, 420),
        "recycled_prob": 0.72,
        "weight_prob": 0.16,
    },
    "Metal": {
        "moisture": (2.5, 1.2),
        "density": (520.0, 95.0),
        "contamination": (8.0, 4.5),
        "calorific": (1.2, 0.8),
        "recyclable_score": (92.0, 5.0),
        "unit_weight": (42.0, 14.0),
        "qty_range": (15, 260),
        "recycled_prob": 0.84,
        "weight_prob": 0.10,
    },
    "Glass": {
        "moisture": (3.0, 1.5),
        "density": (680.0, 110.0),
        "contamination": (9.0, 5.0),
        "calorific": (0.4, 0.3),
        "recyclable_score": (88.0, 6.0),
        "unit_weight": (36.0, 12.0),
        "qty_range": (20, 240),
        "recycled_prob": 0.76,
        "weight_prob": 0.09,
    },
    "Organic": {
        "moisture": (68.0, 9.0),
        "density": (430.0, 65.0),
        "contamination": (16.0, 7.5),
        "calorific": (4.5, 1.2),
        "recyclable_score": (64.0, 12.0),
        "unit_weight": (32.0, 11.0),
        "qty_range": (55, 620),
        "recycled_prob": 0.58,
        "weight_prob": 0.25,
    },
    "Electronic": {
        "moisture": (1.8, 0.9),
        "density": (340.0, 65.0),
        "contamination": (22.0, 9.0),
        "calorific": (9.5, 2.5),
        "recyclable_score": (71.0, 11.0),
        "unit_weight": (28.0, 12.0),
        "qty_range": (8, 130),
        "recycled_prob": 0.52,
        "weight_prob": 0.08,
    },
    "General Waste": {
        "moisture": (34.0, 10.0),
        "density": (245.0, 50.0),
        "contamination": (48.0, 12.0),
        "calorific": (11.0, 3.0),
        "recyclable_score": (22.0, 9.0),
        "unit_weight": (26.0, 10.0),
        "qty_range": (40, 520),
        "recycled_prob": 0.12,
        "weight_prob": 0.15,
    },
}

ZONES = [
    ("Central Business District", "Zone-A", "Commercial", 145000, 0.68, 22),
    ("Harbor Industrial Park", "Zone-B", "Industrial", 78000, 0.82, 18),
    ("Greenwood Residential", "Zone-C", "Residential", 112000, 0.22, 14),
    ("University Quarter", "Zone-D", "Mixed", 96000, 0.45, 16),
    ("Sunrise Suburbs", "Zone-E", "Residential", 84000, 0.18, 12),
    ("Tech Valley Hub", "Zone-F", "Commercial", 128000, 0.64, 20),
    ("Old Town Market", "Zone-G", "Commercial", 105000, 0.58, 21),
    ("Riverside Estates", "Zone-H", "Residential", 62000, 0.15, 10),
    ("Northgate Logistics", "Zone-I", "Industrial", 69000, 0.78, 15),
    ("Oakridge Heights", "Zone-J", "Residential", 54000, 0.14, 9),
    ("Lakeside Eco Park", "Zone-K", "Mixed", 48000, 0.25, 11),
    ("Metro Transit Plaza", "Zone-L", "Mixed", 119000, 0.52, 19),
]

STATUSES = ["Collected", "Sorted", "In Transit", "Pending", "Processed"]
RECYCLING_STATUSES = ["Recycled", "Pending", "Composted", "Disposed", "Under Sorting"]


def _clip(val: float, low: float, high: float) -> float:
    return float(np.clip(val, low, high))


def generate_raw_waste_dataset(n_rows: int = 1400) -> pd.DataFrame:
    probs = [CATEGORY_PROFILES[c]["weight_prob"] for c in CATEGORIES]
    probs = np.array(probs) / sum(probs)

    end_date = datetime(2026, 12, 20)
    start_date = end_date - timedelta(days=364)

    rows = []
    for i in range(1, n_rows + 1):
        category = str(rng.choice(CATEGORIES, p=probs))
        profile = CATEGORY_PROFILES[category]
        zone_info = ZONES[int(rng.integers(0, len(ZONES)))]
        loc_name, zone_code, loc_type, _, _, _ = zone_info

        # Seasonal & location adjustments
        days_offset = int(rng.integers(0, 365))
        col_date = start_date + timedelta(days=days_offset)
        month = col_date.month
        seasonal_factor = 1.0 + 0.12 * np.sin(2 * np.pi * (month - 3) / 12.0)

        qty = round(
            float(rng.uniform(*profile["qty_range"]))
            * seasonal_factor
            * (1.15 if loc_type == "Commercial" else (1.25 if loc_type == "Industrial" else 0.92)),
            2,
        )

        moisture = round(_clip(rng.normal(*profile["moisture"]), 0.5, 95.0), 2)
        density = round(_clip(rng.normal(*profile["density"]), 35.0, 950.0), 2)
        contamination = round(_clip(rng.normal(*profile["contamination"]), 0.5, 90.0), 2)
        calorific = round(_clip(rng.normal(*profile["calorific"]), 0.1, 46.0), 2)
        recyclable_score = round(_clip(rng.normal(*profile["recyclable_score"]), 5.0, 99.0), 2)
        unit_weight = round(_clip(rng.normal(*profile["unit_weight"]), 1.0, 90.0), 2)

        is_recycled = rng.random() < profile["recycled_prob"]
        if category == "Organic" and is_recycled:
            rec_status = "Composted"
            waste_status = "Processed"
        elif is_recycled:
            rec_status = "Recycled"
            waste_status = str(rng.choice(["Processed", "Sorted", "Collected"], p=[0.6, 0.25, 0.15]))
        elif category == "General Waste":
            rec_status = "Disposed"
            waste_status = str(rng.choice(["Processed", "Collected", "Pending"], p=[0.5, 0.3, 0.2]))
        else:
            rec_status = str(rng.choice(["Pending", "Under Sorting", "Disposed"], p=[0.45, 0.35, 0.2]))
            waste_status = str(rng.choice(["Pending", "Collected", "In Transit", "Sorted"], p=[0.35, 0.3, 0.2, 0.15]))

        rows.append(
            {
                "waste_code": f"WST-{col_date.strftime('%y%m')}-{i:04d}",
                "category": category,
                "quantity_kg": qty,
                "location": loc_name,
                "zone": zone_code,
                "location_type": loc_type,
                "collection_date": col_date.strftime("%Y-%m-%d"),
                "waste_status": waste_status,
                "recycling_status": rec_status,
                "moisture_pct": moisture,
                "density_kg_m3": density,
                "contamination_pct": contamination,
                "calorific_value_mj": calorific,
                "recyclable_potential_score": recyclable_score,
                "unit_weight_kg": unit_weight,
            }
        )

    df = pd.DataFrame(rows)

    # Inject controlled data quality defects for realistic ETL demonstration
    n = len(df)
    # 1. Missing values (~4-6% in select columns)
    for col in ["quantity_kg", "moisture_pct", "contamination_pct", "location", "category"]:
        idx = rng.choice(df.index, size=int(n * 0.03), replace=False)
        df.loc[idx, col] = np.nan

    # 2. Inconsistent casing & trailing whitespace
    case_idx = rng.choice(df.index, size=int(n * 0.05), replace=False)
    for idx in case_idx:
        val = df.loc[idx, "category"]
        if pd.notna(val):
            df.loc[idx, "category"] = f"  {str(val).lower()} " if rng.random() < 0.5 else str(val).upper()

    # 3. Invalid negative quantities (to be filtered/corrected in ETL)
    neg_idx = rng.choice(df.index, size=10, replace=False)
    df.loc[neg_idx, "quantity_kg"] = -np.abs(df.loc[neg_idx, "quantity_kg"].fillna(25.0))

    # 4. Exact duplicate rows (~3.5%)
    dup_rows = df.sample(n=50, random_state=SEED)
    df = pd.concat([df, dup_rows], ignore_index=True)

    return df.sample(frac=1.0, random_state=SEED).reset_index(drop=True)


def generate_zone_monthly_dataset() -> pd.DataFrame:
    """
    36 months x 12 zones = 432 observations for:
    - ML Model 2: Random Forest Regressor (predicting monthly waste in kg)
    - ML Experiment 3: K-Means Clustering (High / Medium / Low waste zones)
    """
    rows = []
    start_year = 2024
    for year in range(start_year, start_year + 3):
        for month in range(1, 13):
            # Average ambient temperature curve (Celsius)
            avg_temp_c = round(22.0 + 9.0 * np.sin(2 * np.pi * (month - 4) / 12.0) + rng.normal(0, 1.0), 1)
            rainfall_mm = round(max(10.0, 90.0 + 75.0 * np.cos(2 * np.pi * (month - 7) / 12.0) + rng.normal(0, 15.0)), 1)
            festival_flag = 1 if month in (10, 11, 12) else 0
            year_growth = 1.0 + 0.035 * (year - start_year)

            for loc_name, zone_code, loc_type, population, commercial_ratio, freq in ZONES:
                pop_effective = int(population * (1.0 + 0.018 * (year - start_year)))
                recycling_awareness_idx = round(_clip(0.55 + 0.25 * (1 - commercial_ratio) + rng.normal(0, 0.06), 0.25, 0.95), 3)

                # Transparent physics-inspired formula + realistic noise
                base_per_capita_kg = 1.15 if loc_type == "Commercial" else (1.35 if loc_type == "Industrial" else 0.72)
                monthly_waste_kg = (
                    (pop_effective / 1000.0) * base_per_capita_kg * 30.0
                    + commercial_ratio * 950.0
                    + freq * 68.0
                    + festival_flag * 620.0
                    + max(0, avg_temp_c - 20) * 18.0
                    - recycling_awareness_idx * 380.0
                ) * year_growth + rng.normal(0, 140.0)

                monthly_waste_kg = round(max(500.0, monthly_waste_kg), 2)
                recycled_pct = round(
                    _clip(32.0 + recycling_awareness_idx * 42.0 - commercial_ratio * 8.0 + rng.normal(0, 3.2), 18.0, 82.0),
                    2,
                )
                recycled_kg = round(monthly_waste_kg * recycled_pct / 100.0, 2)

                rows.append(
                    {
                        "year": year,
                        "month": month,
                        "period": f"{year}-{month:02d}",
                        "zone": zone_code,
                        "location": loc_name,
                        "location_type": loc_type,
                        "population": pop_effective,
                        "commercial_ratio": commercial_ratio,
                        "collection_frequency": freq,
                        "avg_temp_c": avg_temp_c,
                        "rainfall_mm": rainfall_mm,
                        "festival_season": festival_flag,
                        "recycling_awareness_idx": recycling_awareness_idx,
                        "total_waste_kg": monthly_waste_kg,
                        "recycled_kg": recycled_kg,
                        "recycling_rate_pct": recycled_pct,
                    }
                )

    return pd.DataFrame(rows)


def main() -> None:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    raw_df = generate_raw_waste_dataset(n_rows=1400)
    raw_path = os.path.join(OUTPUT_DIR, "waste_management_raw.csv")
    raw_df.to_csv(raw_path, index=False)

    zone_df = generate_zone_monthly_dataset()
    zone_path = os.path.join(OUTPUT_DIR, "zone_waste_monthly.csv")
    zone_df.to_csv(zone_path, index=False)

    # Compact sample upload CSV with realistic messy records for live UI demo
    sample_df = raw_df.head(60).copy()
    sample_path = os.path.join(OUTPUT_DIR, "sample_upload.csv")
    sample_df.to_csv(sample_path, index=False)

    print(f"[OK] Saved raw dataset: {raw_path} ({len(raw_df)} rows, {raw_df.isna().sum().sum()} missing cells)")
    print(f"[OK] Saved zone monthly dataset: {zone_path} ({len(zone_df)} rows)")
    print(f"[OK] Saved UI sample upload: {sample_path} ({len(sample_df)} rows)")


if __name__ == "__main__":
    main()
