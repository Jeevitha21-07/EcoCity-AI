"""
EcoCity AI - Standalone Pandas ETL Pipeline
============================================
Extract -> Transform -> Load workflow for waste collection CSV datasets.

Can be executed directly via CLI:
    python etl/pandas_etl.py

Also imported/reused by the FastAPI backend ETL router so both standalone
CLI runs and live web uploads execute identical, tested data engineering logic.
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from typing import Any, Dict, Tuple

import numpy as np
import pandas as pd

STANDARD_CATEGORIES = {
    "plastic": "Plastic",
    "plastics": "Plastic",
    "pet": "Plastic",
    "paper": "Paper",
    "cardboard": "Paper",
    "metal": "Metal",
    "metals": "Metal",
    "aluminum": "Metal",
    "aluminium": "Metal",
    "glass": "Glass",
    "organic": "Organic",
    "bio": "Organic",
    "food": "Organic",
    "compost": "Organic",
    "electronic": "Electronic",
    "e-waste": "Electronic",
    "ewaste": "Electronic",
    "electronics": "Electronic",
    "general waste": "General Waste",
    "general": "General Waste",
    "mixed": "General Waste",
    "residual": "General Waste",
}

RECYCLABLE_CATEGORIES = {"Plastic", "Paper", "Metal", "Glass", "Organic", "Electronic"}

CATEGORY_ALIASES_DEFAULTS = {
    "waste_code": "UNKNOWN",
    "location": "Central Business District",
    "zone": "Zone-A",
    "location_type": "Mixed",
    "waste_status": "Collected",
    "recycling_status": "Pending",
}


def standardize_category(val: Any) -> str:
    if pd.isna(val) or str(val).strip() == "":
        return "General Waste"
    key = str(val).strip().lower()
    if key in STANDARD_CATEGORIES:
        return STANDARD_CATEGORIES[key]
    for token, canonical in STANDARD_CATEGORIES.items():
        if token in key:
            return canonical
    return "General Waste"


def run_pandas_etl(input_csv_path: str, output_csv_path: str) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Executes Extract, Transform, Load on a waste CSV file.
    Returns (cleaned_dataframe, etl_summary_dict).
    """
    # --- EXTRACT ---
    df_raw = pd.read_csv(input_csv_path)
    total_records = int(len(df_raw))
    missing_values_found = int(df_raw.isna().sum().sum())
    exact_duplicates = int(df_raw.duplicated().sum())

    # Normalize column names
    df = df_raw.copy()
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]

    # --- TRANSFORM ---
    # 1. Remove exact duplicate rows
    df = df.drop_duplicates().reset_index(drop=True)
    duplicate_records_found = exact_duplicates

    # Also remove duplicate waste_code rows if present
    if "waste_code" in df.columns:
        before_code_dedup = len(df)
        non_null_mask = df["waste_code"].notna()
        deduped_part = df[non_null_mask].drop_duplicates(subset=["waste_code"], keep="first")
        null_part = df[~non_null_mask]
        df = pd.concat([deduped_part, null_part], ignore_index=True)
        duplicate_records_found += int(before_code_dedup - len(df))

    # 2. Ensure required columns exist
    for col, default_val in CATEGORY_ALIASES_DEFAULTS.items():
        if col not in df.columns:
            df[col] = default_val

    if "category" not in df.columns:
        df["category"] = "General Waste"
    if "quantity_kg" not in df.columns:
        # Support alternate column names
        for alt in ("quantity", "weight_kg", "weight"):
            if alt in df.columns:
                df["quantity_kg"] = df[alt]
                break
        else:
            df["quantity_kg"] = 50.0

    # 3. Standardize text fields & categories
    df["category"] = df["category"].apply(standardize_category)
    for col in ("location", "zone", "location_type", "waste_status", "recycling_status"):
        df[col] = df[col].fillna(CATEGORY_ALIASES_DEFAULTS[col]).astype(str).str.strip()
        df[col] = df[col].replace("", CATEGORY_ALIASES_DEFAULTS[col])

    # 4. Convert numeric columns & handle invalid/missing values
    numeric_cols = [
        "quantity_kg",
        "moisture_pct",
        "density_kg_m3",
        "contamination_pct",
        "calorific_value_mj",
        "recyclable_potential_score",
        "unit_weight_kg",
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # Remove rows with impossible negative/zero quantity > threshold (keep invalid count)
    invalid_qty_mask = df["quantity_kg"].notna() & (df["quantity_kg"] <= 0)
    invalid_records_removed = int(invalid_qty_mask.sum())
    df = df[~invalid_qty_mask].copy()

    # Impute missing quantity with category median (fallback global median)
    global_qty_median = float(df["quantity_kg"].median()) if df["quantity_kg"].notna().any() else 50.0
    df["quantity_kg"] = df.groupby("category")["quantity_kg"].transform(
        lambda s: s.fillna(s.median() if s.notna().any() else global_qty_median)
    ).fillna(global_qty_median).round(2)

    # Impute remaining numeric columns with category median
    defaults_map = {
        "moisture_pct": 18.0,
        "density_kg_m3": 260.0,
        "contamination_pct": 15.0,
        "calorific_value_mj": 12.0,
        "recyclable_potential_score": 70.0,
        "unit_weight_kg": 25.0,
    }
    for col, fallback_val in defaults_map.items():
        if col in df.columns:
            med_global = float(df[col].median()) if df[col].notna().any() else fallback_val
            df[col] = df.groupby("category")[col].transform(
                lambda s: s.fillna(s.median() if s.notna().any() else med_global)
            ).fillna(med_global).round(2)
        else:
            df[col] = fallback_val

    # 5. Parse and standardize collection_date
    if "collection_date" not in df.columns:
        df["collection_date"] = datetime.utcnow().strftime("%Y-%m-%d")
    else:
        parsed_dates = pd.to_datetime(df["collection_date"], errors="coerce")
        fallback_date = pd.Timestamp.utcnow().normalize()
        df["collection_date"] = parsed_dates.fillna(fallback_date).dt.strftime("%Y-%m-%d")

    # 6. Generate missing waste codes
    missing_code_mask = df["waste_code"].isna() | (df["waste_code"].astype(str).isin(["", "UNKNOWN", "nan"]))
    if missing_code_mask.any():
        ts = datetime.utcnow().strftime("%y%m%d%H%M")
        new_codes = [f"ETL-{ts}-{idx:04d}" for idx in range(1, int(missing_code_mask.sum()) + 1)]
        df.loc[missing_code_mask, "waste_code"] = new_codes

    # 7. Derive analytical columns
    df["is_recyclable"] = df["category"].isin(RECYCLABLE_CATEGORIES)
    df["estimated_carbon_saved_kg"] = np.where(
        df["recycling_status"].str.lower().isin(["recycled", "composted"]),
        (df["quantity_kg"] * 0.42).round(2),
        0.0,
    )
    df["quantity_tier"] = pd.cut(
        df["quantity_kg"],
        bins=[0, 100, 300, float("inf")],
        labels=["Low", "Medium", "High"],
    ).astype(str)
    parsed_dt = pd.to_datetime(df["collection_date"])
    df["collection_month"] = parsed_dt.dt.strftime("%Y-%m")

    # 8. Generate aggregated statistics
    category_summary = (
        df.groupby("category")
        .agg(
            record_count=("waste_code", "count"),
            total_quantity_kg=("quantity_kg", "sum"),
            avg_quantity_kg=("quantity_kg", "mean"),
            recycled_count=("recycling_status", lambda s: int(s.str.lower().isin(["recycled", "composted"]).sum())),
        )
        .reset_index()
    )
    category_summary["total_quantity_kg"] = category_summary["total_quantity_kg"].round(2)
    category_summary["avg_quantity_kg"] = category_summary["avg_quantity_kg"].round(2)

    zone_summary = (
        df.groupby("zone")
        .agg(
            record_count=("waste_code", "count"),
            total_quantity_kg=("quantity_kg", "sum"),
        )
        .reset_index()
    )
    zone_summary["total_quantity_kg"] = zone_summary["total_quantity_kg"].round(2)

    # --- LOAD ---
    os.makedirs(os.path.dirname(os.path.abspath(output_csv_path)), exist_ok=True)
    df.to_csv(output_csv_path, index=False)

    summary = {
        "processed_at": datetime.utcnow().isoformat() + "Z",
        "source_file": os.path.basename(input_csv_path),
        "output_file": os.path.basename(output_csv_path),
        "total_records": total_records,
        "missing_values_found": missing_values_found,
        "duplicate_records_found": duplicate_records_found,
        "invalid_records_removed": invalid_records_removed,
        "cleaned_records": int(len(df)),
        "total_quantity_kg": round(float(df["quantity_kg"].sum()), 2),
        "missing_values_after": int(df.isna().sum().sum()),
        "columns_standardized": list(df.columns),
        "category_aggregation": category_summary.to_dict(orient="records"),
        "zone_aggregation": zone_summary.to_dict(orient="records"),
    }

    return df, summary


def main() -> None:
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    input_path = os.path.join(base_dir, "dataset", "waste_management_raw.csv")
    output_path = os.path.join(base_dir, "dataset", "waste_management_clean.csv")
    summary_path = os.path.join(base_dir, "etl", "output", "pandas_etl_summary.json")

    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Input dataset not found: {input_path}. Run dataset/generate_dataset.py first.")

    _, summary = run_pandas_etl(input_path, output_path)
    os.makedirs(os.path.dirname(summary_path), exist_ok=True)
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("[OK] Pandas ETL complete.")
    print(f"     Total raw rows:       {summary['total_records']}")
    print(f"     Missing values found: {summary['missing_values_found']}")
    print(f"     Duplicates removed:   {summary['duplicate_records_found']}")
    print(f"     Invalid rows removed: {summary['invalid_records_removed']}")
    print(f"     Cleaned rows written: {summary['cleaned_records']}")
    print(f"     Cleaned CSV:          {output_path}")
    print(f"     Summary JSON:         {summary_path}")


if __name__ == "__main__":
    main()
