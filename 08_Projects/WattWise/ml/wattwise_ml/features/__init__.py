"""Turn appliance readings and a target time into model features.

To forecast the interval starting at time t, a feature may use only:
  * readings from before t (t-1 is 10 minutes earlier, t-6 is one hour earlier)
  * the clock and calendar of t itself, which are known in advance

Training (``build_features``) and the API (``features_from_window``) both end in
``_assemble``, so the two cannot compute a feature differently.
"""

import numpy as np
import pandas as pd

from wattwise_ml.data import INTERVAL, TARGET

N_READINGS = 6
MAX_READING_WH = 2000

FEATURE_NAMES = [
    "lag_1",
    "lag_2",
    "lag_3",
    "mean_6",
    "hour_sin",
    "hour_cos",
    "day_of_week",
    "is_weekend",
]


def _assemble(previous: np.ndarray, times: pd.DatetimeIndex) -> pd.DataFrame:
    """Build the features.

    ``previous`` has one row per target time and N_READINGS columns, ordered
    t-1, t-2, ... t-6.
    """
    hour = times.hour + times.minute / 60
    # On a circle, 23:50 sits next to 00:00. As a plain number they are far apart.
    angle = 2 * np.pi * np.asarray(hour) / 24
    day = np.asarray(times.dayofweek)  # Monday = 0
    return pd.DataFrame(
        {
            "lag_1": previous[:, 0],
            "lag_2": previous[:, 1],
            "lag_3": previous[:, 2],
            "mean_6": previous.mean(axis=1),
            "hour_sin": np.sin(angle),
            "hour_cos": np.cos(angle),
            "day_of_week": day,
            "is_weekend": (day >= 5).astype(int),
        },
        index=times,
        columns=FEATURE_NAMES,
    )


def build_features(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Features and target for every row that has a full hour of history.

    ``df`` needs the ``date`` and ``Appliances`` columns at 10-minute spacing.
    Both results are indexed by the target time.
    """
    times = pd.DatetimeIndex(df["date"], name="target_time")
    # Shifting by rows means shifting by time only if there are no gaps.
    if (times[1:] - times[:-1] != INTERVAL).any():
        raise ValueError("Readings must be exactly 10 minutes apart, in order.")

    readings = pd.Series(df[TARGET].to_numpy(dtype=float), index=times)
    previous = np.column_stack(
        [readings.shift(k) for k in range(1, N_READINGS + 1)]
    )
    X = _assemble(previous[N_READINGS:], times[N_READINGS:])
    y = readings.iloc[N_READINGS:].rename(TARGET)
    return X, y


def features_from_window(previous_wh, target_time) -> pd.DataFrame:
    """Features for one forecast.

    ``previous_wh`` holds the six readings in Wh, most recent first:
    t-1, t-2, ... t-6. ``target_time`` is the start of the interval to forecast.
    """
    previous = np.asarray(previous_wh, dtype=float)
    if previous.shape != (N_READINGS,):
        raise ValueError(f"Exactly {N_READINGS} previous readings are required.")
    if not np.isfinite(previous).all():
        raise ValueError("Readings must be finite numbers.")
    if (previous < 0).any() or (previous > MAX_READING_WH).any():
        raise ValueError(f"Readings must be between 0 and {MAX_READING_WH} Wh.")

    time = pd.Timestamp(target_time)
    if pd.isna(time):
        raise ValueError("A target time is required.")
    if time.tzinfo is not None:
        raise ValueError("Target time must be local time without a time zone.")
    if time != time.floor(INTERVAL):
        raise ValueError("Target time must be on a 10-minute boundary.")

    times = pd.DatetimeIndex([time], name="target_time")
    return _assemble(previous.reshape(1, -1), times)
