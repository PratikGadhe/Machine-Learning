"""Model definitions, selection rule, and saving and loading."""

import numpy as np
import pytest

from wattwise_ml.features import FEATURE_NAMES, build_features
from wattwise_ml.inference import (
    ArtifactError,
    forecast,
    load_model,
    save_model,
    write_metadata,
)
from wattwise_ml.train.models import MODEL_SPECS, build_estimator, param_grid
from wattwise_ml.train.select import select_model
from wattwise_ml.train.tune import describe_params, tune

SPECS = {spec.key: spec for spec in MODEL_SPECS}


def test_there_are_nine_algorithms():
    assert len(SPECS) == 9


@pytest.mark.parametrize("spec", MODEL_SPECS, ids=lambda s: s.key)
def test_each_model_fits_and_predicts(series, spec):
    X, y = build_features(series)
    predictions = build_estimator(spec).fit(X, y).predict(X)
    assert predictions.shape == (len(X),)
    assert np.isfinite(predictions).all()


@pytest.mark.parametrize("spec", MODEL_SPECS, ids=lambda s: s.key)
def test_every_search_tries_raw_and_log_target(spec):
    assert [grid["func"] for grid in param_grid(spec)] == [[None], [np.log1p]]


def test_tuning_returns_json_friendly_parameters(series):
    X, y = build_features(series)
    search = tune(SPECS["ridge"], X, y, n_iter=3, n_jobs=1)
    params = describe_params(search.best_params_)
    assert set(params) == {"alpha", "day_encoding", "log_target"}


def scores(rmse, mae, spread=1.0):
    wobble = np.array([-2, -1, 0, 1, 2]) * spread
    return {"rmse": (rmse + wobble).tolist(), "mae": (mae + wobble).tolist()}


def test_clear_winner_is_selected_even_if_complex():
    result = select_model(
        {"linear": scores(80, 40), "random_forest": scores(60, 30)}
    )
    assert result["selected"] == "random_forest"


def test_tie_goes_to_the_simpler_model():
    result = select_model(
        {"ridge": scores(60.5, 30.2), "random_forest": scores(60, 30)}
    )
    assert result["selected"] == "ridge"


def test_tie_on_rmse_but_clearly_worse_mae_is_dropped():
    result = select_model(
        {"linear": scores(60.5, 40), "svr": scores(60, 30)}
    )
    assert result["tied"] == ["linear", "svr"]
    assert result["selected"] == "svr"


@pytest.fixture
def saved(series, tmp_path):
    X, y = build_features(series)
    model = build_estimator(SPECS["random_forest"]).fit(X, y)
    entry = save_model(model, tmp_path, "random_forest")
    import sklearn

    metadata = {
        "feature_names": FEATURE_NAMES,
        "library_versions": {"scikit-learn": sklearn.__version__},
        "models": {"random_forest": entry},
    }
    write_metadata(tmp_path, metadata)
    return tmp_path, model, X, metadata


def test_reloaded_model_predicts_identically(saved):
    directory, model, X, _ = saved
    reloaded = load_model(directory, "random_forest")
    assert np.array_equal(reloaded.predict(X), model.predict(X))
    assert forecast(reloaded, [60, 50, 50, 40, 50, 60], "2021-01-01 10:00") >= 0


def test_altered_file_is_not_loaded(saved):
    directory = saved[0]
    with open(directory / "random_forest.joblib", "ab") as f:
        f.write(b"x")
    with pytest.raises(ArtifactError, match="checksum"):
        load_model(directory, "random_forest")


@pytest.mark.parametrize(
    "change, message",
    [
        ({"library_versions": {"scikit-learn": "0.1"}}, "scikit-learn"),
        ({"feature_names": ["other"]}, "feature list"),
    ],
)
def test_incompatible_model_is_not_loaded(saved, change, message):
    directory, _, _, metadata = saved
    write_metadata(directory, {**metadata, **change})
    with pytest.raises(ArtifactError, match=message):
        load_model(directory, "random_forest")


def test_unknown_model_is_reported(saved):
    with pytest.raises(ArtifactError, match="No metadata"):
        load_model(saved[0], "ridge")
