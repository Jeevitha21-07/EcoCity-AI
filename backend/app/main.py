"""
EcoCity AI - FastAPI Application Entry Point
"""

from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError

from app.config import settings
from app.database import Base, SessionLocal, engine, get_db_engine_label
from app.ml.service import ml_service
from app.routers import ai, auth, categories, dashboard, etl, ml, users, waste
from app.seed import seed_database
from app.services.cloudwatch_service import configure_logging
from app.services.s3_service import get_s3_auth_mode, is_s3_configured

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)
configure_logging()
logger = logging.getLogger("ecocity.main")
access_logger = logging.getLogger("ecocity.access")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing EcoCity AI backend (DB=%s)...", get_db_engine_label())

    # Retry briefly on startup so PostgreSQL container finishes accepting connections
    last_err = None
    for attempt in range(1, 11):
        try:
            Base.metadata.create_all(bind=engine)
            last_err = None
            break
        except OperationalError as exc:
            last_err = exc
            logger.warning("Database not ready (attempt %d/10): %s", attempt, exc)
            time.sleep(2)
    if last_err is not None:
        raise last_err

    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    ml_service.load_models()
    logger.info(
        "Ready | DB=%s | ML_Loaded=%s | S3=%s | LLM_Keys=%s",
        get_db_engine_label(),
        ml_service.loaded,
        is_s3_configured(),
        bool(settings.OPENAI_API_KEY or settings.GEMINI_API_KEY),
    )
    yield
    logger.info("Shutting down EcoCity AI backend.")


OPENAPI_TAGS = [
    {"name": "Health", "description": "API liveness and runtime integration diagnostics."},
    {"name": "Authentication", "description": "User registration, JWT login, and current profile lookup."},
    {"name": "Waste Management", "description": "Complete CRUD, search, filtering, and pagination for waste collection records."},
    {"name": "Waste Categories", "description": "Complete CRUD for municipal waste category definitions and recycling targets."},
    {"name": "Dashboard", "description": "Live database KPI statistics and chart series."},
    {"name": "Machine Learning", "description": "Joblib-backed Random Forest Classifier, RF Regressor, K-Means Zone Clustering, and evaluation metrics."},
    {"name": "Generative AI", "description": "Context/role-based AI chatbot, report CRUD/generator, and recycling recommendations."},
    {"name": "Data Engineering & ETL", "description": "CSV upload, Pandas ETL cleaning pipeline, job audit CRUD, and processed CSV download."},
    {"name": "Users & RBAC", "description": "Administrator user provisioning, listing, role assignment, and account lifecycle management."},
]

app = FastAPI(
    title="EcoCity AI – Intelligent Waste Management & Recycling API",
    description=(
        "Industry-structured REST API providing JWT authentication, role-based access control "
        "(Administrator, Waste Management Officer, Recycling Center Manager), full CRUD across "
        "waste records, categories, users, AI reports, and ETL jobs, live Scikit-learn ML "
        "inference, Generative AI features, and Pandas ETL processing."
    ),
    version="1.1.0",
    lifespan=lifespan,
    openapi_tags=OPENAPI_TAGS,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - start) * 1000.0, 2)
    if request.url.path != "/health":
        access_logger.info(
            "%s %s -> %d (%.2fms)",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
            extra={
                "event": "http_request",
                "http_method": request.method,
                "http_path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            },
        )
    return response


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled server error on %s %s: %s", request.method, request.url.path, exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected internal server error occurred. Please check backend logs."},
    )

# Register routers
app.include_router(auth.router)
app.include_router(waste.router)
app.include_router(categories.router)
app.include_router(dashboard.router)
app.include_router(ml.router)
app.include_router(ai.router)
app.include_router(etl.router)
app.include_router(users.router)


@app.get("/", tags=["Health"])
def root():
    return {
        "application": settings.APP_NAME,
        "status": "online",
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "database_engine": get_db_engine_label(),
        "ml_models_loaded": ml_service.loaded,
        "llm_configured": bool(settings.OPENAI_API_KEY or settings.GEMINI_API_KEY),
        "s3_configured": is_s3_configured(),
        "s3_auth_mode": get_s3_auth_mode(),
        "cloudwatch_log_group": settings.CLOUDWATCH_LOG_GROUP,
    }
