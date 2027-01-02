import pandas as pd
import pytest
from sqlalchemy import select

from app.db.models import EnergyReading
from app.repositories import readings as readings_repository
from app.services.readings import load_readings
from wattwise_ml.data import CSV_PATH, load_raw


def synthetic_frame() -> pd.DataFrame:
    """SYNTHETIC readings, only for testing the loader."""
    return pd.DataFrame(
        {
            "date": pd.date_range("2020-01-01", periods=4, freq="10min"),
            "Appliances": [10, 20, 30, 40],
            "lights": [0, 0, 10, 10],
        }
    )


def test_loading_twice_adds_nothing_and_changes_nothing(session):
    df = synthetic_frame()
    assert load_readings(session, df) == 4

    assert load_readings(session, df.assign(Appliances=999)) == 0

    stored = session.scalars(
        select(EnergyReading.appliances_wh).order_by(EnergyReading.recorded_at)
    ).all()
    assert stored == [10, 20, 30, 40]


def test_only_missing_rows_are_added(session):
    df = synthetic_frame()
    load_readings(session, df.iloc[:2])
    assert load_readings(session, df) == 2


def test_a_failed_load_stores_nothing(session):
    df = synthetic_frame().assign(Appliances=[10, 20, 30, -1])
    with pytest.raises(Exception, match="appliances_wh_not_negative"):
        load_readings(session, df)
    session.rollback()
    assert readings_repository.count(session) == 0


@pytest.mark.skipif(not CSV_PATH.exists(), reason="dataset not downloaded")
def test_whole_dataset_loads_once(session):
    df = load_raw()
    assert load_readings(session, df) == 19735
    assert load_readings(session, df) == 0
    assert readings_repository.count(session) == 19735
