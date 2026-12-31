"""
Machine Learning API Router:
- POST /ml/classify    (Random Forest Classifier)
- POST /ml/predict     (Random Forest Regressor)
- GET  /ml/evaluation  (Real evaluation metrics + K-Means cluster results)
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth.security import get_current_user
from app.ml.service import ml_service
from app.models import User
from app.schemas.schemas import (
    ClassifyRequest,
    ClassifyResponse,
    ClusterZoneRequest,
    ClusterZoneResponse,
    PredictRequest,
    PredictResponse,
)

router = APIRouter(prefix="/ml", tags=["Machine Learning"])


@router.post("/classify", response_model=ClassifyResponse)
def classify_waste(
    payload: ClassifyRequest,
    current_user: User = Depends(get_current_user),
):
    try:
        result = ml_service.classify(payload.model_dump())
        return ClassifyResponse(**result)
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))


@router.post("/predict", response_model=PredictResponse)
def predict_waste_generation(
    payload: PredictRequest,
    current_user: User = Depends(get_current_user),
):
    try:
        result = ml_service.predict_waste_generation(payload.model_dump())
        return PredictResponse(**result)
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))


@router.get("/evaluation")
def get_model_evaluation(current_user: User = Depends(get_current_user)):
    try:
        return ml_service.get_evaluation()
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))


@router.post("/cluster-zone", response_model=ClusterZoneResponse)
def classify_zone_cluster(
    payload: ClusterZoneRequest,
    current_user: User = Depends(get_current_user),
):
    try:
        result = ml_service.cluster_zone(payload.model_dump())
        return ClusterZoneResponse(**result)
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
