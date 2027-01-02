"""Do room and weather readings add anything to the recent readings?"""

import pandas as pd

from wattwise_ml.data import load_raw
from wattwise_ml.evaluate import cross_validate_model

SENSOR_COLUMNS = (
    [f"{kind}{i}" for i in range(1, 10) for kind in ("T", "RH_")]
    + ["T_out", "Press_mm_hg", "RH_out", "Windspeed", "Visibility", "Tdewpoint",
       "lights"]
)


def sensor_features(index: pd.DatetimeIndex) -> pd.DataFrame:
    """Sensor values from t-1, the latest a forecast for t may see."""
    raw = load_raw().set_index("date")
    return raw[SENSOR_COLUMNS].shift(1).loc[index]


def sensor_experiment(fitted: dict, X_dev, y_dev) -> dict:
    """Re-validate three tuned models with the sensors added, on the same folds.

    Settings are not re-tuned. A negative difference means sensors helped.
    """
    with_sensors = pd.concat([X_dev, sensor_features(X_dev.index)], axis=1)
    results = {}
    for key in ("ridge", "gradient_boosting", "random_forest"):
        without = cross_validate_model(fitted[key], X_dev, y_dev)
        added = cross_validate_model(fitted[key], with_sensors, y_dev)
        results[key] = {
            "rmse_without": float(without["rmse"].mean()),
            "rmse_with": float(added["rmse"].mean()),
            "rmse_difference_by_fold": (added["rmse"] - without["rmse"]).tolist(),
            "mae_without": float(without["mae"].mean()),
            "mae_with": float(added["mae"].mean()),
        }
    return results
