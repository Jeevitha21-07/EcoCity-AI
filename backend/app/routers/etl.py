"""
Data Engineering & ETL API Router:
- POST /etl/upload     (Upload CSV -> run Pandas ETL -> load new rows into DB)
- GET  /etl/status     (Latest job + ETL job history)
- GET  /etl/download   (Download cleaned CSV for latest or specific job_id)
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from typing import Optional
from uuid import uuid4

import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.auth.security import get_current_user, require_roles
from app.config import settings
from app.database import get_db
from app.etl.service import (
    execute_csv_etl,
    execute_pyspark_etl_demo,
    get_pyspark_artifact_path,
    get_pyspark_etl_status,
)
from app.models import ETLJob, User, WasteRecord
from app.schemas.schemas import ETLJobOut
from app.services.s3_service import upload_file_to_s3

router = APIRouter(prefix="/etl", tags=["Data Engineering & ETL"])


@router.post("/upload", response_model=ETLJobOut, status_code=status.HTTP_201_CREATED)
async def upload_csv_and_run_etl(
    file: UploadFile = File(...),
    load_to_db: bool = Query(default=True, description="Insert cleaned rows into WasteRecords table"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("Administrator", "Waste Management Officer")),
):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only CSV (.csv) files are supported.",
        )

    run_id = uuid4().hex[:8]
    safe_name = os.path.basename(file.filename).replace(" ", "_")
    raw_path = settings.UPLOADS_DIR / f"{run_id}_{safe_name}"
    cleaned_path = settings.PROCESSED_DIR / f"cleaned_{run_id}_{safe_name}"

    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded CSV file is empty.")

    if len(content) > 15 * 1024 * 1024:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="CSV file exceeds 15 MB limit.")

    raw_path.write_bytes(content)

    try:
        cleaned_df, summary = execute_csv_etl(str(raw_path), str(cleaned_path))
    except Exception as exc:
        failed_job = ETLJob(
            filename=file.filename,
            stored_path=str(raw_path),
            status="Failed",
            summary_json=json.dumps({"error": str(exc)}),
            uploaded_by=current_user.id,
        )
        db.add(failed_job)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"ETL processing failed: {exc}",
        )

    loaded_count = 0
    if load_to_db and not cleaned_df.empty:
        existing_codes = {row[0] for row in db.query(WasteRecord.waste_code).all()}
        for _, row in cleaned_df.head(500).iterrows():
            code = str(row["waste_code"])
            if code in existing_codes:
                code = f"{code}-E{run_id[:3].upper()}"
                if code in existing_codes:
                    continue
            existing_codes.add(code)

            try:
                col_date = pd.to_datetime(row["collection_date"]).date()
            except Exception:
                col_date = datetime.utcnow().date()

            db.add(
                WasteRecord(
                    waste_code=code,
                    category=str(row["category"]),
                    quantity_kg=float(row["quantity_kg"]),
                    location=str(row["location"]),
                    zone=str(row["zone"]),
                    location_type=str(row.get("location_type", "Mixed")),
                    collection_date=col_date,
                    waste_status=str(row.get("waste_status", "Collected")),
                    recycling_status=str(row.get("recycling_status", "Pending")),
                    moisture_pct=float(row.get("moisture_pct", 15.0)),
                    density_kg_m3=float(row.get("density_kg_m3", 260.0)),
                    contamination_pct=float(row.get("contamination_pct", 12.0)),
                    calorific_value_mj=float(row.get("calorific_value_mj", 12.0)),
                    recyclable_potential_score=float(row.get("recyclable_potential_score", 70.0)),
                    unit_weight_kg=float(row.get("unit_weight_kg", 25.0)),
                    notes=f"Loaded via ETL upload: {file.filename}",
                    created_by=current_user.id,
                )
            )
            loaded_count += 1
        db.commit()

    s3_key = upload_file_to_s3(str(cleaned_path), f"etl/cleaned/{cleaned_path.name}")

    job = ETLJob(
        filename=file.filename,
        stored_path=str(raw_path),
        cleaned_path=str(cleaned_path),
        s3_key=s3_key,
        total_records=summary["total_records"],
        missing_values_found=summary["missing_values_found"],
        duplicate_records_found=summary["duplicate_records_found"],
        invalid_records_removed=summary["invalid_records_removed"],
        cleaned_records=summary["cleaned_records"],
        records_loaded_db=loaded_count,
        status="Completed",
        summary_json=json.dumps(summary),
        uploaded_by=current_user.id,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return ETLJobOut.model_validate(job)


@router.get("/status")
def get_etl_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    jobs = db.query(ETLJob).order_by(ETLJob.created_at.desc()).limit(25).all()
    latest = ETLJobOut.model_validate(jobs[0]) if jobs else None
    return {
        "has_jobs": len(jobs) > 0,
        "latest_job": latest,
        "jobs": [ETLJobOut.model_validate(j) for j in jobs],
        "default_dataset_available": (settings.DATASET_DIR / "waste_management_clean.csv").exists(),
    }


@router.get("/download")
def download_processed_csv(
    job_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if job_id is not None:
        job = db.query(ETLJob).filter(ETLJob.id == job_id).first()
    else:
        job = (
            db.query(ETLJob)
            .filter(ETLJob.status == "Completed")
            .order_by(ETLJob.created_at.desc())
            .first()
        )

    if job and job.cleaned_path and os.path.exists(job.cleaned_path):
        return FileResponse(
            path=job.cleaned_path,
            filename=f"cleaned_{job.filename}",
            media_type="text/csv",
        )

    # Fallback to baseline ETL-cleaned dataset generated by etl/pandas_etl.py
    baseline = settings.DATASET_DIR / "waste_management_clean.csv"
    if baseline.exists():
        return FileResponse(
            path=str(baseline),
            filename="ecocity_waste_management_clean.csv",
            media_type="text/csv",
        )

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="No processed CSV file is available for download yet.",
    )


@router.get("/sample-csv")
def download_sample_raw_csv():
    sample_path = settings.DATASET_DIR / "sample_upload.csv"
    if not sample_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sample upload CSV not found. Run: python dataset/generate_dataset.py",
        )
    return FileResponse(
        path=str(sample_path),
        filename="ecocity_sample_upload_raw.csv",
        media_type="text/csv",
    )


@router.get(
    "/jobs/{job_id}",
    response_model=ETLJobOut,
    summary="Get single ETL job details",
    responses={404: {"description": "ETL job not found"}},
)
def get_etl_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    job = db.query(ETLJob).filter(ETLJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="ETL job not found.")
    return ETLJobOut.model_validate(job)


@router.delete(
    "/jobs/{job_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete ETL job and temp CSV files (Admin/Officer)",
    responses={
        403: {"description": "Administrator or Waste Management Officer role required"},
        404: {"description": "ETL job not found"},
    },
)
def delete_etl_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("Administrator", "Waste Management Officer")),
):
    job = db.query(ETLJob).filter(ETLJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="ETL job not found.")

    filename = job.filename
    for fpath in (job.stored_path, job.cleaned_path):
        if fpath and os.path.exists(fpath):
            try:
                os.remove(fpath)
            except OSError:
                pass

    db.delete(job)
    db.commit()
    return {"message": f"ETL job '{filename}' deleted successfully.", "id": job_id}


# ---------------------------------------------------------------------------
# PySpark ETL Demonstration Endpoints (distinct from Pandas CSV upload ETL)
# ---------------------------------------------------------------------------
@router.get(
    "/pyspark/status",
    summary="Get PySpark ETL prerequisites and latest real execution results",
    responses={401: {"description": "Authentication required"}},
)
def pyspark_status(current_user: User = Depends(get_current_user)):
    return get_pyspark_etl_status()


@router.post(
    "/pyspark/run",
    summary="Run PySpark ETL pipeline on dataset/waste_management_raw.csv (Admin/Officer)",
    responses={
        403: {"description": "Administrator or Waste Management Officer role required"},
        503: {"description": "Java or PySpark runtime unavailable"},
    },
)
def trigger_pyspark_etl(
    current_user: User = Depends(require_roles("Administrator", "Waste Management Officer")),
):
    try:
        summary = execute_pyspark_etl_demo()
        return {"status": "Completed", "summary": summary}
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"PySpark ETL execution failed: {exc}",
        )


@router.get(
    "/pyspark/download",
    summary="Download PySpark-processed CSV artifact (cleaned/category/monthly/zone)",
    responses={404: {"description": "Artifact not generated yet"}},
)
def download_pyspark_csv(
    artifact: str = Query(default="cleaned", pattern="^(cleaned|category|monthly|zone)$"),
    current_user: User = Depends(get_current_user),
):
    path = get_pyspark_artifact_path(artifact)
    if not path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"PySpark '{artifact}' CSV not found. Run: python etl/pyspark_etl_demo.py",
        )
    return FileResponse(
        path=path,
        filename=f"pyspark_{os.path.basename(path)}",
        media_type="text/csv",
    )
