"""
Pydantic v2 request/response validation schemas for EcoCity AI APIs.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

VALID_ROLES = ("Administrator", "Waste Management Officer", "Recycling Center Manager")
VALID_CATEGORIES = (
    "Plastic",
    "Paper",
    "Metal",
    "Glass",
    "Organic",
    "Electronic",
    "General Waste",
)
VALID_WASTE_STATUSES = ("Collected", "Sorted", "In Transit", "Pending", "Processed")
VALID_RECYCLING_STATUSES = ("Recycled", "Pending", "Composted", "Disposed", "Under Sorting")


# ---------------------------------------------------------------------------
# Auth & Users
# ---------------------------------------------------------------------------
class UserRegister(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    role: Literal["Administrator", "Waste Management Officer", "Recycling Center Manager"] = (
        "Waste Management Officer"
    )
    department: Optional[str] = Field(default="Municipal Operations", max_length=120)

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        if not any(ch.isalpha() for ch in v) or not any(ch.isdigit() for ch in v):
            raise ValueError("Password must contain at least one letter and one number.")
        return v


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr
    role: str
    department: Optional[str] = None
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    department: Optional[str] = Field(default=None, max_length=120)
    role: Optional[Literal["Administrator", "Waste Management Officer", "Recycling Center Manager"]] = None
    is_active: Optional[bool] = None


class AdminUserCreate(UserRegister):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "full_name": "Kavya Menon",
                "email": "kavya.menon@ecocity.ai",
                "password": "Password123",
                "role": "Waste Management Officer",
                "department": "North Zone Collection",
            }
        }
    )
    is_active: bool = True


# ---------------------------------------------------------------------------
# Waste Records
# ---------------------------------------------------------------------------
class WasteRecordBase(BaseModel):
    waste_code: Optional[str] = Field(default=None, max_length=40)
    category: str = Field(..., min_length=2, max_length=60)
    quantity_kg: float = Field(..., gt=0, le=1000000)
    location: str = Field(..., min_length=2, max_length=150)
    zone: str = Field(default="Zone-A", max_length=30)
    location_type: str = Field(default="Mixed", max_length=40)
    collection_date: date = Field(default_factory=date.today)
    waste_status: str = Field(default="Collected", max_length=40)
    recycling_status: str = Field(default="Pending", max_length=40)
    moisture_pct: Optional[float] = Field(default=15.0, ge=0, le=100)
    density_kg_m3: Optional[float] = Field(default=260.0, ge=1, le=5000)
    contamination_pct: Optional[float] = Field(default=12.0, ge=0, le=100)
    calorific_value_mj: Optional[float] = Field(default=12.0, ge=0, le=60)
    recyclable_potential_score: Optional[float] = Field(default=72.0, ge=0, le=100)
    unit_weight_kg: Optional[float] = Field(default=24.0, ge=0.1, le=5000)
    notes: Optional[str] = Field(default=None, max_length=1000)

    @field_validator("category")
    @classmethod
    def check_category(cls, v: str) -> str:
        clean = v.strip()
        matched = next((c for c in VALID_CATEGORIES if c.lower() == clean.lower()), None)
        if not matched:
            raise ValueError(f"Category must be one of: {', '.join(VALID_CATEGORIES)}")
        return matched


class WasteRecordCreate(WasteRecordBase):
    pass


class WasteRecordUpdate(BaseModel):
    category: Optional[str] = None
    quantity_kg: Optional[float] = Field(default=None, gt=0, le=1000000)
    location: Optional[str] = Field(default=None, min_length=2, max_length=150)
    zone: Optional[str] = Field(default=None, max_length=30)
    location_type: Optional[str] = Field(default=None, max_length=40)
    collection_date: Optional[date] = None
    waste_status: Optional[str] = Field(default=None, max_length=40)
    recycling_status: Optional[str] = Field(default=None, max_length=40)
    moisture_pct: Optional[float] = Field(default=None, ge=0, le=100)
    density_kg_m3: Optional[float] = Field(default=None, ge=1, le=5000)
    contamination_pct: Optional[float] = Field(default=None, ge=0, le=100)
    calorific_value_mj: Optional[float] = Field(default=None, ge=0, le=60)
    recyclable_potential_score: Optional[float] = Field(default=None, ge=0, le=100)
    unit_weight_kg: Optional[float] = Field(default=None, ge=0.1, le=5000)
    notes: Optional[str] = Field(default=None, max_length=1000)

    @field_validator("category")
    @classmethod
    def check_category_opt(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        clean = v.strip()
        matched = next((c for c in VALID_CATEGORIES if c.lower() == clean.lower()), None)
        if not matched:
            raise ValueError(f"Category must be one of: {', '.join(VALID_CATEGORIES)}")
        return matched


class WasteRecordOut(WasteRecordBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    waste_code: str
    created_by: Optional[int] = None
    created_at: datetime
    updated_at: datetime


class WasteListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[WasteRecordOut]


# ---------------------------------------------------------------------------
# Machine Learning
# ---------------------------------------------------------------------------
class ClassifyRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "moisture_pct": 6.0,
                "density_kg_m3": 95.0,
                "contamination_pct": 12.0,
                "calorific_value_mj": 35.0,
                "recyclable_potential_score": 82.0,
                "unit_weight_kg": 18.0,
                "quantity_kg": 120.0,
                "location_type": "Commercial",
            }
        }
    )
    moisture_pct: float = Field(..., ge=0, le=100)
    density_kg_m3: float = Field(..., ge=10, le=2000)
    contamination_pct: float = Field(..., ge=0, le=100)
    calorific_value_mj: float = Field(..., ge=0, le=55)
    recyclable_potential_score: float = Field(..., ge=0, le=100)
    unit_weight_kg: float = Field(..., ge=0.1, le=500)
    quantity_kg: float = Field(default=120.0, gt=0, le=50000)
    location_type: Literal["Commercial", "Industrial", "Residential", "Mixed"] = "Mixed"


class ClassifyResponse(BaseModel):
    predicted_category: str
    confidence_score: float
    class_probabilities: Dict[str, float]
    is_recyclable: bool
    recycling_possibility: str
    recommended_disposal_method: str
    model_name: str


class PredictRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "month": 11,
                "population": 115000,
                "commercial_ratio": 0.62,
                "collection_frequency": 20,
                "avg_temp_c": 26.0,
                "rainfall_mm": 70.0,
                "festival_season": 1,
                "recycling_awareness_idx": 0.65,
                "location_type": "Commercial",
            }
        }
    )
    month: int = Field(..., ge=1, le=12)
    population: int = Field(..., ge=1000, le=5000000)
    commercial_ratio: float = Field(..., ge=0.0, le=1.0)
    collection_frequency: int = Field(..., ge=1, le=60)
    avg_temp_c: float = Field(default=25.0, ge=-20, le=55)
    rainfall_mm: float = Field(default=80.0, ge=0, le=1000)
    festival_season: int = Field(default=0, ge=0, le=1)
    recycling_awareness_idx: float = Field(default=0.65, ge=0.0, le=1.0)
    location_type: Literal["Commercial", "Industrial", "Residential", "Mixed"] = "Residential"


class PredictResponse(BaseModel):
    predicted_waste_kg: float
    predicted_waste_tons: float
    estimated_recyclable_kg: float
    zone_tier: str
    model_name: str
    inputs: Dict[str, Any]


class ClusterZoneRequest(BaseModel):
    avg_monthly_waste_kg: float = Field(..., gt=0, le=500000)
    population: int = Field(..., ge=1000, le=5000000)
    commercial_ratio: float = Field(..., ge=0.0, le=1.0)
    collection_frequency: int = Field(..., ge=1, le=60)


class ClusterZoneResponse(BaseModel):
    cluster_id: int
    cluster_label: str
    cluster_color: str
    model_name: str
    inputs: Dict[str, Any]


class WasteCategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    is_recyclable: bool
    recycling_rate_target: float
    disposal_method: str
    color_hex: str
    description: Optional[str] = None


class WasteCategoryCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "Textiles",
                "is_recyclable": True,
                "recycling_rate_target": 60.0,
                "disposal_method": "Fabric sorting, reuse donation, and mechanical fiber recycling",
                "color_hex": "#ec4899",
                "description": "Clothing, linens, and recyclable cotton/synthetic fabrics.",
            }
        }
    )
    name: str = Field(..., min_length=2, max_length=60)
    is_recyclable: bool = True
    recycling_rate_target: float = Field(default=70.0, ge=0.0, le=100.0)
    disposal_method: str = Field(..., min_length=3, max_length=255)
    color_hex: str = Field(default="#16a34a", pattern=r"^#[0-9A-Fa-f]{6}$")
    description: Optional[str] = Field(default=None, max_length=500)


class WasteCategoryUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=60)
    is_recyclable: Optional[bool] = None
    recycling_rate_target: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    disposal_method: Optional[str] = Field(default=None, min_length=3, max_length=255)
    color_hex: Optional[str] = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")
    description: Optional[str] = Field(default=None, max_length=500)


class AIReportUpdate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "report_title": "Q4 Sustainability Review – Approved",
                "report_type": "Executive Waste Audit",
                "summary": "Reviewed by City Sustainability Command.",
            }
        }
    )
    report_title: Optional[str] = Field(default=None, min_length=3, max_length=200)
    report_type: Optional[str] = Field(default=None, min_length=2, max_length=60)
    summary: Optional[str] = Field(default=None, max_length=1000)


# ---------------------------------------------------------------------------
# Generative AI
# ---------------------------------------------------------------------------
class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class AIChatRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "message": "How can our city reduce plastic and organic waste backlog?",
                "history": [],
                "provider": "auto",
                "allow_fallback": True,
            }
        }
    )
    message: str = Field(..., min_length=2, max_length=2000)
    history: List[ChatMessage] = Field(default_factory=list)
    provider: Literal["auto", "openai", "gemini", "fallback"] = "auto"
    allow_fallback: bool = True


class AIChatResponse(BaseModel):
    reply: str
    provider: str
    is_fallback: bool
    provider_error: Optional[str] = None
    context_summary: Dict[str, Any]


class AIReportRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "report_title": "Q4 EcoCity Sustainability Assessment",
                "report_type": "Monthly Sustainability Report",
                "provider": "auto",
                "allow_fallback": True,
            }
        }
    )
    report_title: str = Field(default="EcoCity AI Municipal Sustainability Report", min_length=3, max_length=200)
    report_type: str = Field(default="Monthly Sustainability Report", max_length=60)
    provider: Literal["auto", "openai", "gemini", "fallback"] = "auto"
    allow_fallback: bool = True


class AIReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    report_title: str
    report_type: str
    summary: str
    content_markdown: str
    provider_used: str
    is_fallback: bool = False
    provider_error: Optional[str] = None
    s3_key: Optional[str] = None
    generated_by: Optional[int] = None
    created_at: datetime


class AIRecommendationRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "category": "Plastic",
                "quantity_kg": 250.0,
                "contamination_pct": 12.0,
                "location_type": "Commercial",
                "provider": "auto",
                "allow_fallback": True,
            }
        }
    )
    category: str = Field(..., min_length=2, max_length=60)
    quantity_kg: float = Field(..., gt=0, le=1000000)
    contamination_pct: float = Field(default=10.0, ge=0, le=100)
    location_type: str = Field(default="Commercial", max_length=40)
    provider: Literal["auto", "openai", "gemini", "fallback"] = "auto"
    allow_fallback: bool = True


class AIRecommendationResponse(BaseModel):
    category: str
    quantity_kg: float
    contamination_pct: float
    is_recyclable: bool
    estimated_recovery_kg: float
    estimated_co2_saved_kg: float
    is_estimate_only: bool = True
    environmental_benefit_basis: str
    facility_type: str
    priority_level: str
    sorting_steps: List[str]
    primary_method: str
    hazard_notes: List[str]
    ai_narrative: str
    provider: str
    is_fallback: bool
    provider_error: Optional[str] = None


class AIStatusResponse(BaseModel):
    preferred_provider: str
    active_mode: Literal["live_llm", "rule_based_fallback"]
    openai_configured: bool
    openai_model: str
    gemini_configured: bool
    gemini_model: str
    available_providers: List[str]
    notice: str


# ---------------------------------------------------------------------------
# ETL Jobs
# ---------------------------------------------------------------------------
class ETLJobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    total_records: int
    missing_values_found: int
    duplicate_records_found: int
    invalid_records_removed: int
    cleaned_records: int
    records_loaded_db: int
    status: str
    s3_key: Optional[str] = None
    summary_json: Optional[str] = None
    created_at: datetime
