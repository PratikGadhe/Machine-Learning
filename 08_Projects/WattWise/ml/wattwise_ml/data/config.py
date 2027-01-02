"""Fixed facts about the dataset."""

from pathlib import Path

import pandas as pd

# ml/wattwise_ml/data/config.py -> WattWise/
PROJECT_ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
CSV_NAME = "energydata_complete.csv"
CSV_PATH = RAW_DIR / CSV_NAME

DATASET_URL = (
    "https://archive.ics.uci.edu/static/public/374/appliances+energy+prediction.zip"
)
CSV_SHA256 = "2820bf712ad0275cb18b85a05250926100d8e65ebb9f4d2d016ca91ea152a25d"

TARGET = "Appliances"  # appliance energy, Wh per 10-minute interval
INTERVAL = pd.Timedelta(minutes=10)

# First timestamp of the final test period (the last 20% of the data).
# Nothing before model selection is frozen may explore or score rows from here on.
TEST_START = pd.Timestamp("2016-04-30 08:20:00")

EXPECTED_COLUMNS = [
    "date", "Appliances", "lights",
    "T1", "RH_1", "T2", "RH_2", "T3", "RH_3", "T4", "RH_4", "T5", "RH_5",
    "T6", "RH_6", "T7", "RH_7", "T8", "RH_8", "T9", "RH_9",
    "T_out", "Press_mm_hg", "RH_out", "Windspeed", "Visibility", "Tdewpoint",
    "rv1", "rv2",
]
