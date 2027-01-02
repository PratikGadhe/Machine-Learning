"""Cross-validation that always validates on data later than it trained on."""

import pandas as pd
from sklearn.base import clone

from wattwise_ml.data.split import time_series_folds

from .metrics import compute_metrics, predict_wh


def cross_validate_model(model, X: pd.DataFrame, y: pd.Series) -> pd.DataFrame:
    """One row of metrics and date ranges per fold.

    Pass development data only. A fresh copy of the model is fitted per fold.
    """
    rows = []
    for fold, (train, valid) in enumerate(time_series_folds().split(X), start=1):
        fitted = clone(model).fit(X.iloc[train], y.iloc[train])
        rows.append(
            {
                "fold": fold,
                "train_rows": len(train),
                "valid_rows": len(valid),
                "train_end": X.index[train[-1]],
                "valid_start": X.index[valid[0]],
                "valid_end": X.index[valid[-1]],
                **compute_metrics(y.iloc[valid], predict_wh(fitted, X.iloc[valid])),
            }
        )
    return pd.DataFrame(rows).set_index("fold")


def summarise(folds: pd.DataFrame) -> dict[str, float]:
    """Mean of each metric over the folds, plus the spread of RMSE.

    ``rmse`` is the average of the fold RMSEs, so it is not exactly the square
    root of the average ``mse``.
    """
    summary = {m: float(folds[m].mean()) for m in ("mae", "mse", "rmse", "r2")}
    summary["rmse_std"] = float(folds["rmse"].std(ddof=1))
    return summary
