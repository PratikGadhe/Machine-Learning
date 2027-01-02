"""Hyperparameter search using time-ordered folds and errors in Wh."""

from sklearn.model_selection import GridSearchCV, RandomizedSearchCV

from wattwise_ml.data.split import time_series_folds
from wattwise_ml.evaluate import compute_metrics, predict_wh

from .models import SEED, ModelSpec, build_estimator, param_grid


def neg_rmse_wh(model, X, y) -> float:
    """Search score: higher is better, measured as the model will be served."""
    return -compute_metrics(y, predict_wh(model, X))["rmse"]


def tune(spec: ModelSpec, X, y, *, n_iter: int | None = None, n_jobs: int = -1):
    """Return the fitted search. ``n_iter`` forces a short randomised search."""
    common = dict(
        scoring=neg_rmse_wh,
        cv=time_series_folds(),
        n_jobs=n_jobs,
        refit=True,
        error_score="raise",
    )
    iterations = n_iter or spec.n_iter
    if iterations:
        search = RandomizedSearchCV(
            build_estimator(spec), param_grid(spec),
            n_iter=iterations, random_state=SEED, **common,
        )
    else:
        search = GridSearchCV(build_estimator(spec), param_grid(spec), **common)
    return search.fit(X, y)


def describe_params(params: dict) -> dict:
    """Best parameters in a form that can be written to JSON."""
    readable = {
        "log_target": params.get("func") is not None,
    }
    for key, value in params.items():
        if key in ("func", "inverse_func"):
            continue
        short = key.split("__")[-1]
        if short == "day":
            readable["day_encoding"] = "number" if value == "passthrough" else "one_hot"
        else:
            readable[short] = value.item() if hasattr(value, "item") else value
    return readable
