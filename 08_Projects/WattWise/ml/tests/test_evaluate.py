"""Time split, metrics and baselines."""

import numpy as np
import pandas as pd
import pytest

from wattwise_ml.data import CSV_PATH, TEST_START, load_raw
from wattwise_ml.data.split import N_FOLDS, split_dev_test, time_series_folds
from wattwise_ml.evaluate import (
    PersistenceRegressor,
    compute_metrics,
    cross_validate_model,
    predict_wh,
)
from wattwise_ml.features import build_features


def test_metrics_by_hand():
    m = compute_metrics([10, 20, 30], [10, 20, 36])
    assert m["mae"] == pytest.approx(2)
    assert m["mse"] == pytest.approx(12)
    assert m["rmse"] == pytest.approx(np.sqrt(12))
    assert m["r2"] == pytest.approx(1 - 36 / 200)


def test_negative_predictions_become_zero():
    class Negative:
        def predict(self, X):
            return np.array([-5.0, 5.0])

    assert predict_wh(Negative(), None).tolist() == [0.0, 5.0]


def test_persistence_repeats_the_last_reading(series):
    X, y = build_features(series)
    predictions = PersistenceRegressor().fit(X, y).predict(X)
    assert np.array_equal(predictions[1:], y.to_numpy()[:-1])


def test_every_fold_validates_after_it_trains(series):
    X, _ = build_features(series)
    seen = []
    for train, valid in time_series_folds().split(X):
        assert X.index[train].max() < X.index[valid].min()
        seen.extend(valid)
    assert len(seen) == len(set(seen))  # validation blocks never overlap


def test_cross_validation_returns_one_row_per_fold(series):
    X, y = build_features(series)
    folds = cross_validate_model(PersistenceRegressor(), X, y)
    assert len(folds) == N_FOLDS
    assert (folds["train_end"] < folds["valid_start"]).all()


def test_split_rejects_shuffled_rows(series):
    X, y = build_features(series)
    order = np.random.default_rng(0).permutation(len(X))
    with pytest.raises(ValueError, match="ascending"):
        split_dev_test(X.iloc[order], y.iloc[order])


@pytest.mark.skipif(not CSV_PATH.exists(), reason="dataset not downloaded")
def test_split_of_real_data():
    X, y = build_features(load_raw())
    X_dev, y_dev, X_test, y_test = split_dev_test(X, y)
    assert (len(X_dev), len(X_test)) == (15782, 3947)
    assert X_dev.index.max() < TEST_START == X_test.index.min()
    assert X_dev.index.equals(y_dev.index) and X_test.index.equals(y_test.index)
    assert TEST_START - X_dev.index.max() == pd.Timedelta(minutes=10)
