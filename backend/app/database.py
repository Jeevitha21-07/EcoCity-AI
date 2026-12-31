"""
SQLAlchemy database engine & session factory.
Supports PostgreSQL (primary production/Docker DB) and SQLite (zero-config local dev)
through a single consistent ORM schema.
"""

from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import settings

connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
    future=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)

Base = declarative_base()


def get_db_engine_label() -> str:
    if settings.DATABASE_URL.startswith("postgresql"):
        return "PostgreSQL"
    if settings.DATABASE_URL.startswith("sqlite"):
        return "SQLite (Local Dev)"
    return settings.DATABASE_URL.split(":", 1)[0]


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
