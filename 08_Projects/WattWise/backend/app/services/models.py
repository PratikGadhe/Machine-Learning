"""Registered models and their results. Nothing here trains."""

from sqlalchemy.orm import Session

from app.db.models import Model, TrainingRun
from app.repositories import models as models_repository
from app.schemas.models import (
    Baseline,
    Comparison,
    InputRules,
    Metrics,
    ModelResult,
    ModelSummary,
    SelectedModel,
    TrainingInfo,
    ValidationMetrics,
)
from app.services.errors import NotFound, Unavailable
from app.services.model_store import ModelStore
from app.services.predictions import OBSERVED_MAX_WH, OBSERVED_MIN_WH
from wattwise_ml.features import MAX_READING_WH, N_READINGS


def _summary_fields(row: Model) -> dict:
    return {name: getattr(row, name) for name in ModelSummary.model_fields}


def _result(row: Model) -> ModelResult:
    def metrics(period: str) -> dict:
        return {m: getattr(row, f"{period}_{m}") for m in Metrics.model_fields}

    return ModelResult(
        **_summary_fields(row),
        validation=ValidationMetrics(**metrics("cv"), rmse_std=row.cv_rmse_std),
        test=Metrics(**metrics("test")),
        fit_seconds=row.fit_seconds,
        hyperparameters=row.hyperparameters,
    )


def _training(run: TrainingRun) -> TrainingInfo:
    return TrainingInfo(
        **{name: getattr(run, name) for name in TrainingInfo.model_fields}
    )


def _selected_row(session: Session) -> Model:
    row = models_repository.get_selected(session)
    if row is None:
        raise NotFound("No models are registered.")
    return row


def list_models(session: Session) -> list[ModelSummary]:
    return [
        ModelSummary(**_summary_fields(r))
        for r in models_repository.list_all(session)
    ]


def comparison(session: Session) -> Comparison:
    """Every model of the run that produced the selected one."""
    run = _selected_row(session).run
    return Comparison(
        training=_training(run),
        models=[_result(r) for r in models_repository.list_for_run(session, run.id)],
        baselines=[
            Baseline(name=name, validation=b["cv"], test=b["test"])
            for name, b in run.baseline_metrics.items()
        ],
    )


def selected(session: Session, store: ModelStore) -> SelectedModel:
    row = _selected_row(session)
    try:
        store.current(session)
        loaded = True
    except Unavailable:
        loaded = False
    return SelectedModel(
        model=_result(row),
        training=_training(row.run),
        input_rules=InputRules(
            readings=N_READINGS,
            order="most recent first",
            unit="Wh",
            interval_minutes=10,
            minimum_wh=0,
            maximum_wh=MAX_READING_WH,
            observed_minimum_wh=OBSERVED_MIN_WH,
            observed_maximum_wh=OBSERVED_MAX_WH,
        ),
        loaded=loaded,
    )
