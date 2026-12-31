"""
SQLAlchemy ORM Entities (7 tables matching required Database Design):
1. users
2. waste_categories
3. waste_records
4. collection_records
5. recycling_records
6. etl_jobs
7. ai_reports
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(180), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False, default="Waste Management Officer", index=True)
    department = Column(String(120), nullable=True, default="Municipal Operations")
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    waste_records = relationship("WasteRecord", back_populates="creator")
    etl_jobs = relationship("ETLJob", back_populates="uploader")
    ai_reports = relationship("AIReport", back_populates="author")


class WasteCategory(Base):
    __tablename__ = "waste_categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(60), unique=True, index=True, nullable=False)
    is_recyclable = Column(Boolean, nullable=False, default=True)
    recycling_rate_target = Column(Float, nullable=False, default=70.0)
    disposal_method = Column(String(255), nullable=False)
    color_hex = Column(String(16), nullable=False, default="#16a34a")
    description = Column(Text, nullable=True)


class WasteRecord(Base):
    __tablename__ = "waste_records"

    id = Column(Integer, primary_key=True, index=True)
    waste_code = Column(String(40), unique=True, index=True, nullable=False)
    category = Column(String(60), nullable=False, index=True)
    quantity_kg = Column(Float, nullable=False)
    location = Column(String(150), nullable=False, index=True)
    zone = Column(String(30), nullable=False, default="Zone-A", index=True)
    location_type = Column(String(40), nullable=False, default="Mixed")
    collection_date = Column(Date, nullable=False, default=date.today, index=True)
    waste_status = Column(String(40), nullable=False, default="Collected", index=True)
    recycling_status = Column(String(40), nullable=False, default="Pending", index=True)

    # Physical & ML-relevant features
    moisture_pct = Column(Float, nullable=True, default=15.0)
    density_kg_m3 = Column(Float, nullable=True, default=260.0)
    contamination_pct = Column(Float, nullable=True, default=12.0)
    calorific_value_mj = Column(Float, nullable=True, default=12.0)
    recyclable_potential_score = Column(Float, nullable=True, default=72.0)
    unit_weight_kg = Column(Float, nullable=True, default=24.0)
    notes = Column(Text, nullable=True)

    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    creator = relationship("User", back_populates="waste_records")
    collection_records = relationship(
        "CollectionRecord", back_populates="waste_record", cascade="all, delete-orphan"
    )
    recycling_records = relationship(
        "RecyclingRecord", back_populates="waste_record", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_waste_cat_date", "category", "collection_date"),
        Index("ix_waste_status_recycling", "waste_status", "recycling_status"),
    )


class CollectionRecord(Base):
    __tablename__ = "collection_records"

    id = Column(Integer, primary_key=True, index=True)
    waste_record_id = Column(Integer, ForeignKey("waste_records.id", ondelete="CASCADE"), nullable=False, index=True)
    vehicle_id = Column(String(40), nullable=False)
    collector_name = Column(String(120), nullable=False)
    route_name = Column(String(120), nullable=False)
    collected_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    distance_km = Column(Float, nullable=True, default=12.5)
    fuel_liters = Column(Float, nullable=True, default=3.2)
    status = Column(String(40), nullable=False, default="Completed")

    waste_record = relationship("WasteRecord", back_populates="collection_records")


class RecyclingRecord(Base):
    __tablename__ = "recycling_records"

    id = Column(Integer, primary_key=True, index=True)
    waste_record_id = Column(Integer, ForeignKey("waste_records.id", ondelete="CASCADE"), nullable=False, index=True)
    facility_name = Column(String(150), nullable=False)
    processed_quantity_kg = Column(Float, nullable=False)
    recovered_quantity_kg = Column(Float, nullable=False)
    method = Column(String(100), nullable=False)
    processed_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    verified_by = Column(String(120), nullable=True)

    waste_record = relationship("WasteRecord", back_populates="recycling_records")


class ETLJob(Base):
    __tablename__ = "etl_jobs"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(200), nullable=False)
    stored_path = Column(String(400), nullable=True)
    cleaned_path = Column(String(400), nullable=True)
    s3_key = Column(String(400), nullable=True)
    total_records = Column(Integer, nullable=False, default=0)
    missing_values_found = Column(Integer, nullable=False, default=0)
    duplicate_records_found = Column(Integer, nullable=False, default=0)
    invalid_records_removed = Column(Integer, nullable=False, default=0)
    cleaned_records = Column(Integer, nullable=False, default=0)
    records_loaded_db = Column(Integer, nullable=False, default=0)
    status = Column(String(40), nullable=False, default="Completed", index=True)
    summary_json = Column(Text, nullable=True)
    uploaded_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    uploader = relationship("User", back_populates="etl_jobs")


class AIReport(Base):
    __tablename__ = "ai_reports"

    id = Column(Integer, primary_key=True, index=True)
    report_title = Column(String(200), nullable=False)
    report_type = Column(String(60), nullable=False, default="Monthly Sustainability Report")
    summary = Column(Text, nullable=False)
    content_markdown = Column(Text, nullable=False)
    metrics_snapshot_json = Column(Text, nullable=True)
    provider_used = Column(String(80), nullable=False, default="Rule-Based Fallback")
    s3_key = Column(String(400), nullable=True)
    generated_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    author = relationship("User", back_populates="ai_reports")
