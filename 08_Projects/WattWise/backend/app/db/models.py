"""The four tables of docs/PROJECT_PLAN.md section 8.

A change here needs a new Alembic migration.
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Double,
    ForeignKey,
    Identity,
    Index,
    MetaData,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

# Predictable constraint names, so later migrations can refer to them.
NAMING = {
    "ix": "ix_%(table_name)s_%(column_0_name)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

# Historical readings and target times are the dataset's local clock time.
LOCAL_TIME = DateTime(timezone=False)


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING)
    type_annotation_map = {str: Text, float: Double}


def created_at_column(**kwargs) -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), server_default=func.now(), **kwargs)


class TrainingRun(Base):
    __tablename__ = "training_runs"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    dataset_name: Mapped[str]
    dataset_sha256: Mapped[str]
    train_start: Mapped[datetime] = mapped_column(LOCAL_TIME)
    train_end: Mapped[datetime] = mapped_column(LOCAL_TIME)
    test_start: Mapped[datetime] = mapped_column(LOCAL_TIME)
    test_end: Mapped[datetime] = mapped_column(LOCAL_TIME)
    feature_names: Mapped[list] = mapped_column(JSONB)
    library_versions: Mapped[dict] = mapped_column(JSONB)
    baseline_metrics: Mapped[dict] = mapped_column(JSONB)
    created_at: Mapped[datetime] = created_at_column()

    models: Mapped[list["Model"]] = relationship(
        back_populates="run", passive_deletes="all"
    )


class Model(Base):
    __tablename__ = "models"

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    run_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("training_runs.id", ondelete="RESTRICT"), index=True
    )
    name: Mapped[str]
    algorithm: Mapped[str]
    version: Mapped[str]
    cv_mae: Mapped[float]
    cv_mse: Mapped[float]
    cv_rmse: Mapped[float]
    cv_r2: Mapped[float]
    cv_rmse_std: Mapped[float]
    test_mae: Mapped[float]
    test_mse: Mapped[float]
    test_rmse: Mapped[float]
    test_r2: Mapped[float]
    fit_seconds: Mapped[float | None]
    hyperparameters: Mapped[dict | None] = mapped_column(JSONB)
    artifact_path: Mapped[str]
    artifact_sha256: Mapped[str]
    is_selected: Mapped[bool] = mapped_column(server_default=text("false"))
    created_at: Mapped[datetime] = created_at_column()

    run: Mapped[TrainingRun] = relationship(back_populates="models")
    predictions: Mapped[list["Prediction"]] = relationship(
        back_populates="model", passive_deletes="all"
    )

    __table_args__ = (
        UniqueConstraint("algorithm", "version", name="uq_models_algorithm_version"),
        # Only rows with is_selected are indexed, so at most one can be true.
        Index(
            "uq_models_one_selected",
            "is_selected",
            unique=True,
            postgresql_where=text("is_selected"),
        ),
    )


class Prediction(Base):
    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    model_id: Mapped[int] = mapped_column(
        ForeignKey("models.id", ondelete="RESTRICT"), index=True
    )
    target_time: Mapped[datetime] = mapped_column(LOCAL_TIME)
    input_data: Mapped[dict] = mapped_column(JSONB)
    predicted_wh: Mapped[float]
    created_at: Mapped[datetime] = created_at_column(index=True)

    model: Mapped[Model] = relationship(back_populates="predictions")

    __table_args__ = (
        CheckConstraint("predicted_wh >= 0", name="predicted_wh_not_negative"),
    )


class EnergyReading(Base):
    __tablename__ = "energy_readings"

    recorded_at: Mapped[datetime] = mapped_column(LOCAL_TIME, primary_key=True)
    appliances_wh: Mapped[int]
    lights_wh: Mapped[int]

    __table_args__ = (
        CheckConstraint("appliances_wh >= 0", name="appliances_wh_not_negative"),
        CheckConstraint("lights_wh >= 0", name="lights_wh_not_negative"),
    )
