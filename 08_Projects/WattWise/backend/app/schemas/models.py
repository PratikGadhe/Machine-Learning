import uuid
from datetime import datetime

from pydantic import BaseModel


class Metrics(BaseModel):
    mae: float
    mse: float
    rmse: float
    r2: float


class ValidationMetrics(Metrics):
    rmse_std: float


class ModelSummary(BaseModel):
    id: int
    name: str
    algorithm: str
    version: str
    is_selected: bool
    created_at: datetime


class ModelResult(ModelSummary):
    validation: ValidationMetrics
    test: Metrics
    fit_seconds: float | None
    hyperparameters: dict | None


class Baseline(BaseModel):
    name: str
    validation: Metrics
    test: Metrics


class TrainingInfo(BaseModel):
    id: uuid.UUID
    dataset_name: str
    dataset_sha256: str
    train_start: datetime
    train_end: datetime
    test_start: datetime
    test_end: datetime
    feature_names: list[str]
    library_versions: dict[str, str]


class Comparison(BaseModel):
    training: TrainingInfo
    models: list[ModelResult]
    baselines: list[Baseline]


class InputRules(BaseModel):
    readings: int
    order: str
    unit: str
    interval_minutes: int
    minimum_wh: float
    maximum_wh: float
    observed_minimum_wh: float
    observed_maximum_wh: float


class SelectedModel(BaseModel):
    model: ModelResult
    training: TrainingInfo
    input_rules: InputRules
    loaded: bool
