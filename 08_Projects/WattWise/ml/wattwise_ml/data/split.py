"""Split by time: the past trains, the future tests."""

import pandas as pd
from sklearn.model_selection import TimeSeriesSplit

from .config import TEST_START

N_FOLDS = 5


def split_dev_test(X: pd.DataFrame, y: pd.Series):
    """Return (X_dev, y_dev, X_test, y_test), cut at TEST_START.

    The test part must not be scored until a model has been selected.
    """
    if not X.index.equals(y.index) or not X.index.is_monotonic_increasing:
        raise ValueError("X and y must share one time index in ascending order.")
    dev = X.index < TEST_START
    return X[dev], y[dev], X[~dev], y[~dev]


def time_series_folds() -> TimeSeriesSplit:
    """Expanding window: each fold trains on all data before its validation block."""
    return TimeSeriesSplit(n_splits=N_FOLDS)
