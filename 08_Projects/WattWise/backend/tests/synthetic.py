"""A miniature training run on SYNTHETIC data. Not a result of any kind."""

import numpy as np
import pandas as pd
import sklearn
from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeRegressor

from wattwise_ml.features import FEATURE_NAMES, build_features
from wattwise_ml.inference import save_model, write_metadata

ESTIMATORS = {
    "linear": ("Linear Regression", LinearRegression()),
    "decision_tree": ("Decision Tree", DecisionTreeRegressor(max_depth=4)),
}


def build_synthetic_run(root, run_id: str, selected: str):
    rng = np.random.default_rng(0)
    series = pd.DataFrame(
        {
            "date": pd.date_range("2020-01-01", periods=300, freq="10min"),
            "Appliances": rng.integers(1, 50, 300) * 10,
        }
    )
    X, y = build_features(series)
    directory = root / run_id
    metrics = {"mae": 1.0, "mse": 4.0, "rmse": 2.0, "r2": 0.5}

    models, files = {}, {}
    for position, (key, (name, estimator)) in enumerate(ESTIMATORS.items()):
        files[key] = save_model(estimator.fit(X, y), directory, key)
        models[key] = {
            "name": name,
            "version": run_id,
            "cv": {**metrics, "rmse": 2.0 + position, "rmse_std": 0.1},
            "test": metrics,
            "fit_seconds": 0.1,
            "hyperparameters": {"log_target": False},
            "artifact": {
                "path": f"artifacts/{run_id}/{files[key]['file']}",
                "sha256": files[key]["sha256"],
            },
        }
    write_metadata(
        directory,
        {
            "feature_names": FEATURE_NAMES,
            "library_versions": {"scikit-learn": sklearn.__version__},
            "models": files,
        },
    )
    report = {
        "run_id": run_id,
        "quick_run": False,
        "dataset": {"name": "synthetic", "sha256": "0" * 64},
        "split": {
            k: "2020-01-01T00:00:00"
            for k in ("train_start", "train_end", "test_start", "test_end")
        },
        "feature_names": FEATURE_NAMES,
        "library_versions": {"scikit-learn": sklearn.__version__},
        "baselines": {"median": {"cv": metrics, "test": metrics}},
        "selection": {"selected": selected},
        "models": models,
    }
    return report, root
