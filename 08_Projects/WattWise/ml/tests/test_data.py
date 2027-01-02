"""Tests for dataset loading and validation.

The small frames built by ``make_frame`` are synthetic. They only exercise the
validation rules and are never used for analysis or training.
"""

import pandas as pd
import pytest

from wattwise_ml.data import (
    CSV_PATH,
    EXPECTED_COLUMNS,
    INTERVAL,
    TEST_START,
    DataValidationError,
    load_raw,
    validate,
)


def make_frame(rows: int = 5) -> pd.DataFrame:
    df = pd.DataFrame(1.0, index=range(rows), columns=EXPECTED_COLUMNS)
    df["date"] = pd.date_range("2020-01-01", periods=rows, freq=INTERVAL)
    return df


def test_valid_frame_passes():
    validate(make_frame())


def test_missing_column_is_rejected():
    with pytest.raises(DataValidationError, match="lights"):
        validate(make_frame().drop(columns="lights"))


def test_empty_frame_is_rejected():
    with pytest.raises(DataValidationError, match="no rows"):
        validate(make_frame().iloc[:0])


def test_gap_in_time_is_rejected():
    with pytest.raises(DataValidationError, match="10 minutes"):
        validate(make_frame().drop(index=2))


def test_duplicate_timestamp_is_rejected():
    df = make_frame()
    df.loc[2, "date"] = df.loc[1, "date"]
    with pytest.raises(DataValidationError, match="10 minutes"):
        validate(df)


def test_missing_value_is_rejected_not_filled():
    df = make_frame()
    df.loc[1, "T1"] = None
    with pytest.raises(DataValidationError, match="1 missing"):
        validate(df)
    assert pd.isna(df.loc[1, "T1"])


def test_negative_energy_is_rejected():
    df = make_frame()
    df.loc[1, "Appliances"] = -10
    with pytest.raises(DataValidationError, match="negative"):
        validate(df)


def test_text_in_numeric_column_is_rejected():
    df = make_frame().astype({"T1": object})
    df.loc[1, "T1"] = "warm"
    with pytest.raises(DataValidationError, match="non-numeric"):
        validate(df)


def test_changed_file_fails_checksum(tmp_path):
    path = tmp_path / "changed.csv"
    make_frame().to_csv(path, index=False)
    with pytest.raises(DataValidationError, match="checksum"):
        load_raw(path)


def test_absent_file_explains_how_to_get_it(tmp_path):
    with pytest.raises(FileNotFoundError, match="wattwise_ml.data.download"):
        load_raw(tmp_path / "none.csv")


@pytest.mark.skipif(not CSV_PATH.exists(), reason="dataset not downloaded")
def test_real_dataset():
    df = load_raw()
    assert df.shape == (19735, 29)
    assert df["date"].iloc[0] == pd.Timestamp("2016-01-11 17:00")
    assert df["date"].iloc[-1] == pd.Timestamp("2016-05-27 18:00")
    # TEST_START marks the last 20% of the rows.
    assert df.index[df["date"] == TEST_START].tolist() == [int(len(df) * 0.8)]
