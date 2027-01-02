"""The nine algorithms and what is tuned for each.

Every model has the same shape:

    TransformedTargetRegressor          (optionally models log(1 + Wh))
      └─ Pipeline: encode day → [scale] → algorithm

Keeping preprocessing inside the pipeline means it is fitted on the training
part of each fold only, and is saved together with the model.
"""

from dataclasses import dataclass

import numpy as np
from scipy.stats import loguniform
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import ElasticNet, Lasso, LinearRegression, Ridge
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import SVR
from sklearn.tree import DecisionTreeRegressor

SEED = 0


@dataclass(frozen=True)
class ModelSpec:
    key: str
    name: str
    estimator: object
    grid: dict
    scaled: bool  # distance- and penalty-based models need scaled inputs
    n_iter: int | None = None  # None: try every combination


def _one_hot_day() -> OneHotEncoder:
    return OneHotEncoder(categories=[list(range(7))], sparse_output=False)


def build_estimator(spec: ModelSpec) -> TransformedTargetRegressor:
    steps = [
        (
            "prep",
            ColumnTransformer(
                [("day", "passthrough", ["day_of_week"])], remainder="passthrough"
            ),
        )
    ]
    if spec.scaled:
        steps.append(("scale", StandardScaler()))
    steps.append(("model", spec.estimator))
    return TransformedTargetRegressor(regressor=Pipeline(steps))


def param_grid(spec: ModelSpec) -> list[dict]:
    """The algorithm's own settings, crossed with the two experiments."""
    base = {f"regressor__model__{k}": v for k, v in spec.grid.items()}
    if spec.scaled:
        # Day as a number 0-6, or one column per day.
        base["regressor__prep__day"] = ["passthrough", _one_hot_day()]
    return [
        {**base, "func": [None], "inverse_func": [None]},
        {**base, "func": [np.log1p], "inverse_func": [np.expm1]},
    ]


# Listed from simplest to most complex. The selection rule uses this order.
_ALPHAS = [0.0001, 0.001, 0.01, 0.1, 1, 10]

MODEL_SPECS = [
    ModelSpec("linear", "Linear Regression", LinearRegression(), {}, True),
    ModelSpec(
        "ridge", "Ridge Regression", Ridge(),
        {"alpha": [0.01, 0.1, 1, 10, 100, 1000]}, True,
    ),
    ModelSpec(
        "lasso", "Lasso Regression", Lasso(max_iter=50_000),
        {"alpha": _ALPHAS}, True,
    ),
    ModelSpec(
        "elastic_net", "Elastic Net", ElasticNet(max_iter=50_000),
        {"alpha": _ALPHAS, "l1_ratio": [0.2, 0.5, 0.8]}, True,
    ),
    ModelSpec(
        "decision_tree", "Decision Tree", DecisionTreeRegressor(random_state=SEED),
        {"max_depth": [3, 4, 5, 6, 8, 10, None],
         "min_samples_leaf": [5, 20, 50, 100, 200]}, False,
    ),
    ModelSpec(
        "knn", "KNN", KNeighborsRegressor(),
        {"n_neighbors": [5, 10, 20, 30, 50, 80, 120],
         "weights": ["uniform", "distance"]}, True,
    ),
    ModelSpec(
        "svr", "Support Vector Regression", SVR(cache_size=1000),
        {"C": loguniform(0.3, 300), "epsilon": loguniform(0.01, 10),
         "gamma": loguniform(0.003, 0.3)}, True, n_iter=30,
    ),
    ModelSpec(
        "gradient_boosting", "Gradient Boosting",
        GradientBoostingRegressor(random_state=SEED),
        {"n_estimators": [100, 200, 400], "learning_rate": [0.01, 0.02, 0.05, 0.1],
         "max_depth": [2, 3, 4], "min_samples_leaf": [1, 10, 30, 100],
         "subsample": [0.7, 1.0]}, False, n_iter=40,
    ),
    ModelSpec(
        "random_forest", "Random Forest",
        RandomForestRegressor(random_state=SEED),
        {"n_estimators": [200, 400], "max_depth": [6, 10, 14, None],
         "min_samples_leaf": [1, 3, 10, 30], "max_features": [0.3, 0.5, 0.8, 1.0]},
        False, n_iter=25,
    ),
]
