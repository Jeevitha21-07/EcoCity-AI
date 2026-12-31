"""
Generative AI API Router:
- GET    /ai/status               (Configured LLM provider status; never leaks keys)
- POST   /ai/chat                 (Multi-turn, DB-context-aware & role-based chatbot)
- POST   /ai/generate-report      (Live DB stats -> LLM/fallback report saved to DB)
- GET    /ai/reports              (List saved reports)
- GET    /ai/reports/{report_id}  (Fetch single report)
- PUT    /ai/reports/{report_id}  (Rename/update report metadata)
- DELETE /ai/reports/{report_id}  (Delete report — Admin or author)
- POST   /ai/recommendations      (Category/quantity/contamination recycling guidance)
"""

from __future__ import annotations

import json
from typing import List
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.ai.service import (
    AIProviderUnavailableError,
    generate_chat_reply,
    generate_recycling_recommendation,
    generate_sustainability_report,
    get_ai_provider_status,
)
from app.auth.security import get_current_user
from app.database import get_db
from app.models import AIReport, User, WasteCategory
from app.schemas.schemas import (
    AIChatRequest,
    AIChatResponse,
    AIRecommendationRequest,
    AIRecommendationResponse,
    AIReportOut,
    AIReportRequest,
    AIReportUpdate,
    AIStatusResponse,
)
from app.services.analytics_service import compute_dashboard_charts, compute_dashboard_stats
from app.services.s3_service import upload_bytes_to_s3

router = APIRouter(prefix="/ai", tags=["Generative AI"])


def _report_to_out(report: AIReport, provider_error: str | None = None) -> AIReportOut:
    is_fb = "fallback" in (report.provider_used or "").lower()
    return AIReportOut(
        id=report.id,
        report_title=report.report_title,
        report_type=report.report_type,
        summary=report.summary,
        content_markdown=report.content_markdown,
        provider_used=report.provider_used,
        is_fallback=is_fb,
        provider_error=provider_error,
        s3_key=report.s3_key,
        generated_by=report.generated_by,
        created_at=report.created_at,
    )


@router.get(
    "/status",
    response_model=AIStatusResponse,
    summary="Get Generative AI provider status",
    responses={401: {"description": "Authentication required"}},
)
def ai_status(current_user: User = Depends(get_current_user)):
    return AIStatusResponse(**get_ai_provider_status())


@router.post(
    "/chat",
    response_model=AIChatResponse,
    summary="AI Waste Management Chatbot",
    responses={
        503: {"description": "Requested live LLM provider unavailable and allow_fallback=false"},
    },
)
def ai_chat(
    payload: AIChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stats = compute_dashboard_stats(db)
    history = [m.model_dump() for m in payload.history]
    try:
        result = generate_chat_reply(
            message=payload.message,
            history=history,
            stats=stats,
            user_role=current_user.role,
            provider=payload.provider,
            allow_fallback=payload.allow_fallback,
        )
    except AIProviderUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
    return AIChatResponse(**result)


@router.post(
    "/generate-report",
    response_model=AIReportOut,
    summary="Generate and persist AI sustainability report",
    responses={
        503: {"description": "Requested live LLM provider unavailable and allow_fallback=false"},
    },
)
def ai_generate_report(
    payload: AIReportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stats = compute_dashboard_stats(db)
    charts = compute_dashboard_charts(db)
    cats_meta = [
        {"name": c.name, "is_recyclable": c.is_recyclable, "target_pct": c.recycling_rate_target}
        for c in db.query(WasteCategory).order_by(WasteCategory.id.asc()).all()
    ]
    try:
        generated = generate_sustainability_report(
            report_title=payload.report_title,
            report_type=payload.report_type,
            stats=stats,
            charts=charts,
            user_role=current_user.role,
            categories_meta=cats_meta,
            provider=payload.provider,
            allow_fallback=payload.allow_fallback,
        )
    except AIProviderUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))

    s3_key = upload_bytes_to_s3(
        generated["content_markdown"].encode("utf-8"),
        f"reports/{payload.report_type.lower().replace(' ', '_')}_{current_user.id}_{uuid4().hex[:6]}.md",
        content_type="text/markdown",
    )

    report = AIReport(
        report_title=payload.report_title,
        report_type=payload.report_type,
        summary=generated["summary"],
        content_markdown=generated["content_markdown"],
        metrics_snapshot_json=json.dumps(generated["metrics_snapshot"]),
        provider_used=generated["provider_used"],
        s3_key=s3_key,
        generated_by=current_user.id,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return _report_to_out(report, provider_error=generated.get("provider_error"))


@router.get("/reports", response_model=List[AIReportOut], summary="List saved AI reports")
def list_ai_reports(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    reports = db.query(AIReport).order_by(AIReport.created_at.desc()).limit(25).all()
    return [_report_to_out(r) for r in reports]


@router.get(
    "/reports/{report_id}",
    response_model=AIReportOut,
    summary="Get AI report by ID",
    responses={404: {"description": "AI report not found"}},
)
def get_ai_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = db.query(AIReport).filter(AIReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="AI report not found.")
    return _report_to_out(report)


@router.put(
    "/reports/{report_id}",
    response_model=AIReportOut,
    summary="Update AI report metadata (Admin or author)",
    responses={
        403: {"description": "Forbidden"},
        404: {"description": "AI report not found"},
    },
)
def update_ai_report(
    report_id: int,
    payload: AIReportUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = db.query(AIReport).filter(AIReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="AI report not found.")
    if current_user.role != "Administrator" and report.generated_by != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only an Administrator or the report author can update this report.",
        )
    for field, value in payload.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(report, field, value.strip() if isinstance(value, str) else value)
    db.commit()
    db.refresh(report)
    return _report_to_out(report)


@router.delete(
    "/reports/{report_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete AI report (Admin or author)",
    responses={
        403: {"description": "Forbidden"},
        404: {"description": "AI report not found"},
    },
)
def delete_ai_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = db.query(AIReport).filter(AIReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="AI report not found.")
    if current_user.role != "Administrator" and report.generated_by != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only an Administrator or the report author can delete this report.",
        )
    db.delete(report)
    db.commit()
    return {"message": "AI report deleted successfully.", "id": report_id}


@router.post(
    "/recommendations",
    response_model=AIRecommendationResponse,
    summary="Generate recycling recommendations",
    responses={
        503: {"description": "Requested live LLM provider unavailable and allow_fallback=false"},
    },
)
def ai_recommendations(
    payload: AIRecommendationRequest,
    current_user: User = Depends(get_current_user),
):
    try:
        result = generate_recycling_recommendation(
            category=payload.category,
            quantity_kg=payload.quantity_kg,
            contamination_pct=payload.contamination_pct,
            location_type=payload.location_type,
            user_role=current_user.role,
            provider=payload.provider,
            allow_fallback=payload.allow_fallback,
        )
    except AIProviderUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
    return AIRecommendationResponse(**result)
