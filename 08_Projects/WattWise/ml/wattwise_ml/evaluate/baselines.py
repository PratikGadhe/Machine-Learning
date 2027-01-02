"""Simple forecasts that a real model has to beat."""

import numpy as np
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.dummy import DummyRegressor


class PersistenceRegressor(RegressorMixin, BaseEstimator):
    """Forecast that the next reading equals the last one (``lag_1``)."""

    def fit(self, X, y=None):
        self.is_fitted_ = True  # nothing to learn
        return self

    def predict(self, X):
        return np.asarray(X["lag_1"], dtype=float)


def make_baselines() -> dict:
    return {
        "median": DummyRegressor(strategy="median"),
        "persistence": PersistenceRegressor(),
    }
