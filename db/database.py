"""SQLAlchemy tables and engine for the local SQLite database."""

import os
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATABASE_PATH = PROJECT_ROOT / "db" / "ckd_dashboard.db"
DATABASE_URL_ENV = "CKD_DATABASE_URL"


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now)


class Assessment(Base):
    __tablename__ = "assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    patient_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    doctor_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now)
    values: Mapped[dict] = mapped_column(JSON, nullable=False)
    label: Mapped[str] = mapped_column(String(16), nullable=False)
    predicted_class: Mapped[int] = mapped_column(Integer, nullable=False)
    probability_ckd: Mapped[float | None] = mapped_column(Float, nullable=True)
    model_name: Mapped[str] = mapped_column(String(64), nullable=False)
    missing_fields: Mapped[list] = mapped_column(JSON, nullable=False)
    factors: Mapped[list] = mapped_column(JSON, nullable=False)


def database_url() -> str:
    """CKD_DATABASE_URL if set, otherwise the SQLite file in db/."""

    return os.environ.get(DATABASE_URL_ENV) or f"sqlite:///{DEFAULT_DATABASE_PATH.as_posix()}"


def make_engine(url: str | None = None) -> Engine:
    """Create the engine and any missing tables."""

    engine = create_engine(url or database_url())
    Base.metadata.create_all(engine)
    return engine
