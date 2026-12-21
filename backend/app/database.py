"""SQLAlchemy persistence for predictions and verified treatment guidance."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, Float, JSON, String, Text, create_engine, func, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker


class Base(DeclarativeBase):
    pass


class Treatment(Base):
    __tablename__ = "treatments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    disease_name: Mapped[str] = mapped_column(String(100), index=True)
    crop_applicability: Mapped[str] = mapped_column(String(200))
    product_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    active_ingredient: Mapped[str | None] = mapped_column(String(200), nullable=True)
    formulation_concentration: Mapped[str | None] = mapped_column(String(200), nullable=True)
    verified_dosage: Mapped[str | None] = mapped_column(String(500), nullable=True)
    application_method: Mapped[str | None] = mapped_column(Text, nullable=True)
    application_timing: Mapped[str | None] = mapped_column(Text, nullable=True)
    safety_precautions: Mapped[str | None] = mapped_column(Text, nullable=True)
    pre_harvest_interval: Mapped[str | None] = mapped_column(String(200), nullable=True)
    official_source: Mapped[str | None] = mapped_column(Text, nullable=True)
    expert_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    verification_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PredictionRecord(Base):
    __tablename__ = "predictions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    predicted_class: Mapped[str | None] = mapped_column(String(100), nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    probabilities: Mapped[dict[str, float] | None] = mapped_column(JSON, nullable=True)
    uncertainty_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )


def build_engine(database_url: str):
    database_url = normalize_database_url(database_url)
    connect_args: dict[str, Any] = {}
    if database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
        if database_url.startswith("sqlite:///") and ":memory:" not in database_url:
            db_path = Path(database_url.removeprefix("sqlite:///"))
            if not db_path.is_absolute():
                db_path = Path.cwd() / db_path
            db_path.parent.mkdir(parents=True, exist_ok=True)
    return create_engine(database_url, connect_args=connect_args, pool_pre_ping=True)


def normalize_database_url(database_url: str) -> str:
    if database_url.startswith(("postgres://", "postgresql://")):
        return "postgresql+psycopg://" + database_url.split("://", 1)[1]
    return database_url


def create_session_factory(engine):
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def initialize_database(engine) -> None:
    Base.metadata.create_all(engine)


def save_prediction(session: Session, result: dict[str, Any]) -> PredictionRecord:
    record = PredictionRecord(
        id=str(uuid4()),
        status=result["status"],
        predicted_class=result["predicted_class"],
        confidence=result["confidence"],
        probabilities=result["probabilities"],
        uncertainty_reason=result["uncertainty_reason"],
    )
    session.add(record)
    session.commit()
    session.refresh(record)
    return record


def find_prediction(session: Session, prediction_id: str) -> PredictionRecord | None:
    return session.get(PredictionRecord, prediction_id)


def verified_treatments(session: Session, disease_name: str) -> list[Treatment]:
    statement = (
        select(Treatment)
        .where(
            Treatment.disease_name == disease_name,
            Treatment.expert_verified.is_(True),
            Treatment.official_source.is_not(None),
            func.trim(Treatment.official_source) != "",
            Treatment.verification_date.is_not(None),
        )
        .order_by(Treatment.verification_date.desc())
    )
    return list(session.scalars(statement))
