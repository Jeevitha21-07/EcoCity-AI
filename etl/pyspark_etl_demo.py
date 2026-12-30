"""
EcoCity AI - PySpark ETL Pipeline & Demonstration
=================================================
Demonstrates distributed big-data processing with Apache Spark (PySpark)
on the existing waste management dataset (`dataset/waste_management_raw.csv`):

1. Auto-configures JAVA_HOME (from PATH if unset) and PYSPARK_PYTHON.
2. Loads CSV with schema inference & captures schema inspection.
3. Audits missing values per column and total missing cells.
4. Removes exact duplicates and duplicate waste_code rows.
5. Filters invalid negative/zero quantities.
6. Standardizes categories, imputes missing values, and computes derived columns.
7. Performs category-wise, monthly, and zone-wise aggregations.
8. Exports cleaned records, aggregation CSVs, and a structured summary JSON
   (`etl/output/pyspark_summary.json`) for inspection in the web dashboard.

Execution Instructions:
    python etl/pyspark_etl_demo.py

Prerequisites:
    - Java 17 (or Java 11+) installed (JAVA_HOME auto-detected from PATH if unset).
    - pip install pyspark
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_INPUT = BASE_DIR / "dataset" / "waste_management_raw.csv"
DEFAULT_OUTPUT_DIR = BASE_DIR / "etl" / "output" / "pyspark_processed"
DEFAULT_SUMMARY_PATH = BASE_DIR / "etl" / "output" / "pyspark_summary.json"
DEFAULT_CLEAN_CSV = DEFAULT_OUTPUT_DIR / "waste_management_pyspark_clean.csv"


def configure_spark_env() -> Dict[str, Any]:
    """
    Checks Java and PySpark availability and sets JAVA_HOME / PYSPARK_PYTHON
    for the current process if they are not already configured.
    """
    java_exe = shutil.which("java")
    if not os.environ.get("JAVA_HOME") and java_exe:
        # Resolve symlinks if present and walk up from <JAVA_HOME>/bin/java
        java_path = Path(java_exe).resolve()
        if java_path.parent.name.lower() == "bin":
            os.environ["JAVA_HOME"] = str(java_path.parent.parent)

    os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
    os.environ.setdefault("PYSPARK_DRIVER_PYTHON", sys.executable)
    os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")

    return {
        "java_exe": java_exe,
        "java_home": os.environ.get("JAVA_HOME", ""),
        "hadoop_home": os.environ.get("HADOOP_HOME", ""),
        "python_exe": sys.executable,
    }


def check_pyspark_prerequisites() -> Dict[str, Any]:
    env_info = configure_spark_env()
    pyspark_version: Optional[str] = None
    pyspark_ok = False
    try:
        import pyspark

        pyspark_version = pyspark.__version__
        pyspark_ok = True
    except ImportError:
        pass

    java_ok = bool(env_info["java_exe"] or env_info["java_home"])
    ready = pyspark_ok and java_ok
    issues = []
    if not pyspark_ok:
        issues.append("PySpark is not installed. Run: pip install pyspark")
    if not java_ok:
        issues.append("Java 11/17 runtime not found. Install Temurin JDK 17 and set JAVA_HOME.")

    return {
        "ready": ready,
        "pyspark_installed": pyspark_ok,
        "pyspark_version": pyspark_version,
        "java_available": java_ok,
        "java_home": env_info["java_home"] or None,
        "hadoop_home_configured": bool(env_info["hadoop_home"]),
        "issues": issues,
    }


def _export_dataframe_csv(df: Any, spark_dir: Path, single_csv_path: Path) -> str:
    """
    Attempts native Spark distributed CSV write first.
    On Windows environments without HADOOP_HOME/winutils.exe, Spark's Hadoop
    NativeIO writer may fail; if so, writes the Spark-computed DataFrame via
    Pandas/Python CSV export and transparently returns the method used.
    """
    spark_dir.parent.mkdir(parents=True, exist_ok=True)
    try:
        df.coalesce(1).write.mode("overwrite").option("header", "true").csv(str(spark_dir))
        # Also copy the generated part file to a predictable single CSV path
        part_files = list(spark_dir.glob("part-*.csv"))
        if part_files:
            shutil.copy2(part_files[0], single_csv_path)
        return "spark_native_csv"
    except Exception as exc:
        err_short = str(exc).splitlines()[0][:180]
        print(f"[WARN] Native Spark CSV write unavailable ({err_short}). Using Spark->Pandas CSV export.")
        pdf = df.toPandas()
        pdf.to_csv(single_csv_path, index=False)
        return "spark_collect_to_csv_fallback (Windows HADOOP_HOME/winutils unavailable)"


def run_pyspark_etl(
    input_path: Path = DEFAULT_INPUT,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    summary_path: Path = DEFAULT_SUMMARY_PATH,
) -> Dict[str, Any]:
    """
    Executes the full PySpark ETL pipeline and saves genuine execution metrics
    and outputs to disk. Raises RuntimeError with clear guidance if blocked.
    """
    start_ts = time.perf_counter()
    prereq = check_pyspark_prerequisites()
    if not prereq["ready"]:
        raise RuntimeError("PySpark ETL prerequisites missing: " + " | ".join(prereq["issues"]))

    if not Path(input_path).exists():
        raise FileNotFoundError(
            f"Input dataset not found: {input_path}. Run: python dataset/generate_dataset.py"
        )

    from pyspark.sql import SparkSession
    from pyspark.sql import functions as F
    from pyspark.sql.window import Window

    print("[INFO] Starting SparkSession for EcoCity AI PySpark ETL...")
    print(f"[INFO] JAVA_HOME={prereq['java_home']} | PySpark={prereq['pyspark_version']}")

    spark = (
        SparkSession.builder.appName("EcoCity-AI-Waste-ETL")
        .master("local[*]")
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.ui.enabled", "false")
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")

    try:
        # 1. EXTRACT
        raw_df = (
            spark.read.option("header", "true")
            .option("inferSchema", "true")
            .csv(str(input_path))
        )
        raw_count = int(raw_df.count())
        schema_fields = [
            {
                "name": field.name,
                "type": field.dataType.simpleString(),
                "nullable": bool(field.nullable),
            }
            for field in raw_df.schema.fields
        ]
        print(f"[EXTRACT] Loaded {raw_count} raw rows across {len(schema_fields)} columns.")

        # Schema preview in console
        print("\n=== Inferred Schema (PySpark) ===")
        raw_df.printSchema()

        # 2. MISSING VALUE AUDIT (before cleaning)
        null_exprs = [
            F.sum(F.when(F.col(c).isNull() | (F.trim(F.col(c).cast("string")) == ""), 1).otherwise(0)).alias(c)
            for c in raw_df.columns
        ]
        null_row = raw_df.agg(*null_exprs).collect()[0].asDict()
        missing_by_column = {k: int(v or 0) for k, v in null_row.items() if (v or 0) > 0}
        missing_values_found = int(sum(missing_by_column.values()))
        print(f"[AUDIT] Missing cells found before cleaning: {missing_values_found} -> {missing_by_column}")

        # 3. TRANSFORM — Deduplicate exact rows + duplicate waste_code
        dedup_exact_df = raw_df.dropDuplicates()
        exact_dup_removed = raw_count - int(dedup_exact_df.count())

        if "waste_code" in dedup_exact_df.columns:
            before_code_dedup = int(dedup_exact_df.count())
            non_null_codes = dedup_exact_df.filter(F.col("waste_code").isNotNull()).dropDuplicates(["waste_code"])
            null_codes = dedup_exact_df.filter(F.col("waste_code").isNull())
            df = non_null_codes.unionByName(null_codes)
            code_dup_removed = before_code_dedup - int(df.count())
        else:
            df = dedup_exact_df
            code_dup_removed = 0

        duplicate_records_removed = exact_dup_removed + code_dup_removed

        # Standardize category text & handle missing text fields
        df = df.withColumn(
            "category_raw_clean",
            F.lower(F.trim(F.coalesce(F.col("category"), F.lit("general waste")))),
        )
        df = df.withColumn(
            "category",
            F.when(F.col("category_raw_clean").isin("plastic", "plastics", "pet"), F.lit("Plastic"))
            .when(F.col("category_raw_clean").isin("paper", "cardboard"), F.lit("Paper"))
            .when(F.col("category_raw_clean").isin("metal", "metals", "aluminum", "aluminium"), F.lit("Metal"))
            .when(F.col("category_raw_clean") == "glass", F.lit("Glass"))
            .when(F.col("category_raw_clean").isin("organic", "bio", "food", "compost"), F.lit("Organic"))
            .when(F.col("category_raw_clean").isin("electronic", "e-waste", "ewaste", "electronics"), F.lit("Electronic"))
            .otherwise(F.lit("General Waste")),
        ).drop("category_raw_clean")

        df = (
            df.withColumn("location", F.trim(F.coalesce(F.col("location"), F.lit("Central Business District"))))
            .withColumn("zone", F.trim(F.coalesce(F.col("zone"), F.lit("Zone-A"))))
            .withColumn("waste_status", F.trim(F.coalesce(F.col("waste_status"), F.lit("Collected"))))
            .withColumn("recycling_status", F.trim(F.coalesce(F.col("recycling_status"), F.lit("Pending"))))
            .withColumn("quantity_kg", F.col("quantity_kg").cast("double"))
            .withColumn("moisture_pct", F.col("moisture_pct").cast("double"))
            .withColumn("contamination_pct", F.col("contamination_pct").cast("double"))
        )

        # Filter invalid negative / zero quantities (keep nulls temporarily so we can impute them)
        invalid_qty_count = int(
            df.filter(F.col("quantity_kg").isNotNull() & (F.col("quantity_kg") <= 0)).count()
        )
        df = df.filter(F.col("quantity_kg").isNull() | (F.col("quantity_kg") > 0))

        # Impute missing numeric values using category medians (fallback global median)
        global_qty_med = float(df.approxQuantile("quantity_kg", [0.5], 0.01)[0] or 100.0)
        cat_medians = (
            df.groupBy("category")
            .agg(
                F.percentile_approx("quantity_kg", 0.5).alias("med_qty"),
                F.percentile_approx("moisture_pct", 0.5).alias("med_moisture"),
                F.percentile_approx("contamination_pct", 0.5).alias("med_contam"),
            )
        )
        df = df.join(cat_medians, on="category", how="left")
        df = (
            df.withColumn(
                "quantity_kg",
                F.round(F.coalesce(F.col("quantity_kg"), F.col("med_qty"), F.lit(global_qty_med)), 2),
            )
            .withColumn(
                "moisture_pct",
                F.round(F.coalesce(F.col("moisture_pct"), F.col("med_moisture"), F.lit(15.0)), 2),
            )
            .withColumn(
                "contamination_pct",
                F.round(F.coalesce(F.col("contamination_pct"), F.col("med_contam"), F.lit(12.0)), 2),
            )
            .drop("med_qty", "med_moisture", "med_contam")
        )

        # Derived columns
        df = (
            df.withColumn(
                "is_recyclable",
                F.col("category").isin(["Plastic", "Paper", "Metal", "Glass", "Organic", "Electronic"]),
            )
            .withColumn(
                "estimated_carbon_saved_kg",
                F.when(
                    F.lower(F.col("recycling_status")).isin(["recycled", "composted"]),
                    F.round(F.col("quantity_kg") * F.lit(0.42), 2),
                ).otherwise(F.lit(0.0)),
            )
            .withColumn(
                "quantity_tier",
                F.when(F.col("quantity_kg") <= 100, F.lit("Low"))
                .when(F.col("quantity_kg") <= 300, F.lit("Medium"))
                .otherwise(F.lit("High")),
            )
            .withColumn("collection_month", F.substring(F.col("collection_date").cast("string"), 1, 7))
        )

        clean_count = int(df.count())
        total_waste_kg = float(df.agg(F.round(F.sum("quantity_kg"), 2)).collect()[0][0] or 0.0)
        total_carbon_est_kg = float(
            df.agg(F.round(F.sum("estimated_carbon_saved_kg"), 2)).collect()[0][0] or 0.0
        )

        print(
            f"[TRANSFORM] Duplicates removed: {duplicate_records_removed} "
            f"(exact={exact_dup_removed}, waste_code={code_dup_removed}) | "
            f"Invalid rows removed: {invalid_qty_count} | Cleaned rows: {clean_count}"
        )

        # 4. AGGREGATIONS (Category, Monthly, Zone-wise)
        category_agg = (
            df.groupBy("category")
            .agg(
                F.count("*").alias("total_records"),
                F.round(F.sum("quantity_kg"), 2).alias("total_waste_kg"),
                F.round(F.avg("quantity_kg"), 2).alias("avg_waste_kg"),
                F.round(F.sum("estimated_carbon_saved_kg"), 2).alias("estimated_carbon_saved_kg"),
            )
            .orderBy(F.desc("total_waste_kg"))
        )

        monthly_agg = (
            df.groupBy("collection_month")
            .agg(
                F.count("*").alias("total_records"),
                F.round(F.sum("quantity_kg"), 2).alias("total_waste_kg"),
                F.round(
                    F.sum(
                        F.when(
                            F.lower(F.col("recycling_status")).isin(["recycled", "composted"]),
                            F.col("quantity_kg"),
                        ).otherwise(0.0)
                    ),
                    2,
                ).alias("recycled_waste_kg"),
            )
            .withColumn(
                "recycling_rate_pct",
                F.when(
                    F.col("total_waste_kg") > 0,
                    F.round(F.col("recycled_waste_kg") / F.col("total_waste_kg") * 100.0, 2),
                ).otherwise(0.0),
            )
            .orderBy("collection_month")
        )

        zone_agg = (
            df.groupBy("zone", "location")
            .agg(
                F.count("*").alias("total_records"),
                F.round(F.sum("quantity_kg"), 2).alias("total_waste_kg"),
                F.round(F.avg("contamination_pct"), 2).alias("avg_contamination_pct"),
            )
            .orderBy(F.desc("total_waste_kg"))
        )

        # Add rank column using Spark Window function for demonstration
        rank_window = Window.orderBy(F.desc("total_waste_kg"))
        zone_agg = zone_agg.withColumn("volume_rank", F.dense_rank().over(rank_window))

        print("\n=== Category Aggregation (PySpark) ===")
        category_agg.show(truncate=False)

        print("=== Monthly Aggregation (PySpark) ===")
        monthly_agg.show(truncate=False)

        print("=== Zone Aggregation (PySpark) ===")
        zone_agg.show(truncate=False)

        # 5. EXPORT
        output_dir.mkdir(parents=True, exist_ok=True)
        clean_export_method = _export_dataframe_csv(
            df, output_dir / "cleaned_records", output_dir / "waste_management_pyspark_clean.csv"
        )
        cat_export_method = _export_dataframe_csv(
            category_agg, output_dir / "category_aggregation", output_dir / "category_aggregation.csv"
        )
        monthly_export_method = _export_dataframe_csv(
            monthly_agg, output_dir / "monthly_aggregation", output_dir / "monthly_aggregation.csv"
        )
        zone_export_method = _export_dataframe_csv(
            zone_agg, output_dir / "zone_aggregation", output_dir / "zone_aggregation.csv"
        )

        duration_sec = round(time.perf_counter() - start_ts, 2)

        summary: Dict[str, Any] = {
            "engine": "Apache Spark (PySpark)",
            "status": "Completed",
            "processed_at": datetime.now(timezone.utc).isoformat(),
            "duration_seconds": duration_sec,
            "pyspark_version": prereq["pyspark_version"],
            "java_home": prereq["java_home"],
            "hadoop_home_configured": prereq["hadoop_home_configured"],
            "export_method": clean_export_method,
            "source_file": Path(input_path).name,
            "output_csv": "waste_management_pyspark_clean.csv",
            "total_records": raw_count,
            "missing_values_found": missing_values_found,
            "missing_by_column": missing_by_column,
            "duplicate_records_removed": duplicate_records_removed,
            "exact_duplicates_removed": exact_dup_removed,
            "invalid_records_removed": invalid_qty_count,
            "cleaned_records": clean_count,
            "total_waste_kg": total_waste_kg,
            "estimated_carbon_saved_kg": total_carbon_est_kg,
            "schema": schema_fields,
            "category_aggregation": [r.asDict() for r in category_agg.collect()],
            "monthly_aggregation": [r.asDict() for r in monthly_agg.collect()],
            "zone_aggregation": [r.asDict() for r in zone_agg.collect()],
            "artifacts": {
                "cleaned_csv": str((output_dir / "waste_management_pyspark_clean.csv").relative_to(BASE_DIR)).replace("\\", "/"),
                "category_csv": str((output_dir / "category_aggregation.csv").relative_to(BASE_DIR)).replace("\\", "/"),
                "monthly_csv": str((output_dir / "monthly_aggregation.csv").relative_to(BASE_DIR)).replace("\\", "/"),
                "zone_csv": str((output_dir / "zone_aggregation.csv").relative_to(BASE_DIR)).replace("\\", "/"),
                "summary_json": str(Path(summary_path).relative_to(BASE_DIR)).replace("\\", "/"),
            },
            "export_details": {
                "cleaned": clean_export_method,
                "category": cat_export_method,
                "monthly": monthly_export_method,
                "zone": zone_export_method,
            },
        }

        summary_path.parent.mkdir(parents=True, exist_ok=True)
        with open(summary_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)

        print(f"[LOAD] Exported cleaned CSV & aggregations to: {output_dir}")
        print(f"[LOAD] Saved summary JSON to: {summary_path} (elapsed={duration_sec}s)")
        return summary
    finally:
        spark.stop()


def load_pyspark_summary(summary_path: Path = DEFAULT_SUMMARY_PATH) -> Optional[Dict[str, Any]]:
    if not Path(summary_path).exists():
        return None
    with open(summary_path, "r", encoding="utf-8") as f:
        return json.load(f)


def main() -> None:
    try:
        summary = run_pyspark_etl()
        print(
            f"\n[OK] PySpark ETL completed successfully in {summary['duration_seconds']}s "
            f"({summary['total_records']} raw -> {summary['cleaned_records']} cleaned rows)."
        )
    except Exception as exc:
        print(f"[ERROR] PySpark ETL failed: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
