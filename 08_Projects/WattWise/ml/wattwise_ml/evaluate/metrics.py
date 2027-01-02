"""The four metrics, and the one way predictions are made."""

import numpy as np
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


def predict_wh(model, X) -> np.ndarray:
    """Predict in Wh. Energy cannot be negative, so negative outputs become 0."""
    return np.clip(model.predict(X), 0, None)


def compute_metrics(y_true, y_pred) -> dict[str, float]:
    mse = mean_squared_error(y_true, y_pred)
    return {
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "mse": float(mse),
        "rmse": float(np.sqrt(mse)),
        "r2": float(r2_score(y_true, y_pred)),
    }
