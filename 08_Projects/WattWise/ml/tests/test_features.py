"""Feature values, leakage checks and training/API parity."""

import numpy as np
import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from wattwise_ml.data import CSV_PATH, TARGET, load_raw
from wattwise_ml.features import (
    FEATURE_NAMES,
    N_READINGS,
    build_features,
    features_from_window,
)

VALID_READINGS = [60, 50, 50, 40, 50, 60]


def test_hand_calculated_row():
    # Saturday 2 January 2021, 06:00. Readings oldest first in the frame.
    df = pd.DataFrame(
        {
            "date": pd.date_range("2021-01-02 05:00", periods=7, freq="10min"),
            TARGET: [10, 20, 30, 40, 50, 60, 999],
        }
    )
    X, y = build_features(df)
    row = X.iloc[0]
    assert y.tolist() == [999]
    assert (row["lag_1"], row["lag_2"], row["lag_3"]) == (60, 50, 40)
    assert row["mean_6"] == 35
    assert row["hour_sin"] == pytest.approx(1.0)
    assert row["hour_cos"] == pytest.approx(0.0, abs=1e-12)
    assert row["day_of_week"] == 5
    assert row["is_weekend"] == 1


def test_shape_and_names(series):
    X, y = build_features(series)
    assert list(X.columns) == FEATURE_NAMES
    assert len(X) == len(y) == len(series) - N_READINGS
    assert X.index.equals(y.index)
    assert not X.isna().any().any()


@pytest.mark.parametrize("position", [N_READINGS, 50, 200, 299])
def test_no_feature_uses_the_target_time_or_later(series, position):
    """Rewrite the present and future: features at t must not move."""
    time = series["date"].iloc[position]
    changed = series.copy()
    changed.loc[position:, TARGET] += 5000

    before, _ = build_features(series)
    after, _ = build_features(changed)

    assert_frame_equal(before.loc[:time], after.loc[:time])


def test_features_do_use_the_previous_reading(series):
    """Guards the leakage test: features that ignore readings would also pass it."""
    position = 50
    time = series["date"].iloc[position]
    changed = series.copy()
    changed.loc[position - 1, TARGET] += 5000

    before, _ = build_features(series)
    after, _ = build_features(changed)

    assert after.loc[time, "lag_1"] == before.loc[time, "lag_1"] + 5000


def test_gap_in_series_is_rejected(series):
    with pytest.raises(ValueError, match="10 minutes"):
        build_features(series.drop(index=100))


def assert_same_as_training(df, positions):
    X, _ = build_features(df)
    for position in positions:
        time = df["date"].iloc[position]
        previous = df[TARGET].iloc[position - N_READINGS:position][::-1]
        single = features_from_window(previous.tolist(), time)
        assert_frame_equal(single, X.loc[[time]], check_dtype=False, check_freq=False)


def test_single_forecast_matches_training(series):
    assert_same_as_training(series, [6, 7, 150, 299])


@pytest.mark.skipif(not CSV_PATH.exists(), reason="dataset not downloaded")
def test_single_forecast_matches_training_on_real_data():
    df = load_raw()
    positions = np.random.default_rng(0).choice(
        np.arange(N_READINGS, len(df)), size=200, replace=False
    )
    assert_same_as_training(df, positions)


@pytest.mark.parametrize(
    "readings, time, message",
    [
        (VALID_READINGS[:5], "2021-01-01 10:00", "Exactly 6"),
        ([np.nan] + VALID_READINGS[1:], "2021-01-01 10:00", "finite"),
        ([-10] + VALID_READINGS[1:], "2021-01-01 10:00", "between"),
        ([2001] + VALID_READINGS[1:], "2021-01-01 10:00", "between"),
        (VALID_READINGS, "2021-01-01 10:05", "boundary"),
        (VALID_READINGS, "2021-01-01 10:00+01:00", "time zone"),
        (VALID_READINGS, None, "required"),
    ],
)
def test_bad_forecast_input_is_rejected(readings, time, message):
    with pytest.raises(ValueError, match=message):
        features_from_window(readings, time)
