"""The rules the database itself enforces.

Every row here is SYNTHETIC test data in the throwaway test database.
"""

from datetime import datetime

import pytest
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from app.db.models import EnergyReading, Model, Prediction, TrainingRun

WHEN = datetime(2020, 1, 1, 10, 0)


def make_run() -> TrainingRun:
    return TrainingRun(
        dataset_name="synthetic", dataset_sha256="0" * 64,
        train_start=WHEN, train_end=WHEN, test_start=WHEN, test_end=WHEN,
        feature_names=["a"], library_versions={}, baseline_metrics={},
    )


def make_model(run, algorithm="ridge", **changes) -> Model:
    metrics = {
        f"{period}_{name}": 1.0
        for period in ("cv", "test")
        for name in ("mae", "mse", "rmse", "r2")
    }
    values = dict(
        run=run, name="Synthetic", algorithm=algorithm, version="v1",
        cv_rmse_std=0.1, artifact_path="x", artifact_sha256="0" * 64, **metrics,
    )
    return Model(**(values | changes))


def make_prediction(model, predicted_wh=50.0) -> Prediction:
    return Prediction(
        model=model, target_time=WHEN,
        input_data={"readings": [1] * 6, "source": "manual"},
        predicted_wh=predicted_wh,
    )


def assert_rejected(session, constraint):
    with pytest.raises(IntegrityError) as error:
        session.flush()
    assert error.value.orig.diag.constraint_name == constraint


def test_related_rows_and_defaults_are_stored(session):
    model = make_model(make_run())
    session.add(make_prediction(model))
    session.commit()

    stored = session.scalars(select(Prediction)).one()
    assert stored.model.run.dataset_name == "synthetic"
    assert stored.input_data["source"] == "manual"
    assert stored.created_at.tzinfo is not None
    assert stored.target_time.tzinfo is None
    assert stored.model.is_selected is False


def test_negative_prediction_is_rejected(session):
    session.add(make_prediction(make_model(make_run()), predicted_wh=-1))
    assert_rejected(session, "ck_predictions_predicted_wh_not_negative")


def test_negative_reading_is_rejected(session):
    session.add(EnergyReading(recorded_at=WHEN, appliances_wh=-10, lights_wh=0))
    assert_rejected(session, "ck_energy_readings_appliances_wh_not_negative")


def test_only_one_model_can_be_selected(session):
    run = make_run()
    session.add_all(
        [
            make_model(run, "ridge", is_selected=True),
            make_model(run, "lasso", is_selected=True),
        ]
    )
    assert_rejected(session, "uq_models_one_selected")


def test_many_models_can_be_unselected(session):
    run = make_run()
    session.add_all([make_model(run, "ridge"), make_model(run, "lasso")])
    session.flush()


def test_same_algorithm_and_version_twice_is_rejected(session):
    run = make_run()
    session.add_all([make_model(run), make_model(run)])
    assert_rejected(session, "uq_models_algorithm_version")


def test_model_with_predictions_cannot_be_deleted(session):
    model = make_model(make_run())
    session.add(make_prediction(model))
    session.commit()
    with pytest.raises(IntegrityError):
        session.execute(delete(Model).where(Model.id == model.id))


def test_run_with_models_cannot_be_deleted(session):
    run = make_run()
    session.add(make_model(run))
    session.commit()
    with pytest.raises(IntegrityError):
        session.execute(delete(TrainingRun).where(TrainingRun.id == run.id))
