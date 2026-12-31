"""
Backend ETL adapter reusing etl/pandas_etl.py and etl/pyspark_etl_demo.py
so CLI scripts and REST endpoints execute identical, non-duplicated logic.
"""

from __future__ import annotations

import sys
from typing import Any, Dict, Optional, Tuple

import pandas as pd

from app.config import PROJECT_ROOT

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from etl.pandas_etl import run_pandas_etl  # noqa: E402
from etl.pyspark_etl_demo import (  # noqa: E402
    DEFAULT_CLEAN_CSV,
    DEFAULT_OUTPUT_DIR,
    check_pyspark_prerequisites,
    load_pyspark_summary,
    run_pyspark_etl,
)


def execute_csv_etl(input_path: str, output_path: str) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    return run_pandas_etl(input_path, output_path)


def get_pyspark_etl_status() -> Dict[str, Any]:
    prereq = check_pyspark_prerequisites()
    summary = load_pyspark_summary()
    return {
        "prerequisites": prereq,
        "has_results": summary is not None,
        "summary": summary,
        "cleaned_csv_available": DEFAULT_CLEAN_CSV.exists(),
    }


def execute_pyspark_etl_demo() -> Dict[str, Any]:
    return run_pyspark_etl()


def get_pyspark_artifact_path(artifact: str = "cleaned") -> Optional[str]:
    file_map = {
        "cleaned": DEFAULT_OUTPUT_DIR / "waste_management_pyspark_clean.csv",
        "category": DEFAULT_OUTPUT_DIR / "category_aggregation.csv",
        "monthly": DEFAULT_OUTPUT_DIR / "monthly_aggregation.csv",
        "zone": DEFAULT_OUTPUT_DIR / "zone_aggregation.csv",
    }
    target = file_map.get(artifact)
    if target and target.exists():
        return str(target)
    return None
