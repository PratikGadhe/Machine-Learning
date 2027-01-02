"""Load the historical readings. Safe to run again.

Usage, from WattWise/: python backend/scripts/load_readings.py
"""

from sqlalchemy.orm import Session

from app.db.session import get_engine
from app.services.readings import load_readings
from wattwise_ml.data import load_raw


def main() -> None:
    df = load_raw()  # verifies the checksum and structure first
    with Session(get_engine()) as session:
        added = load_readings(session, df)
    print(f"{added:,} readings added, {len(df) - added:,} already present.")


if __name__ == "__main__":
    main()
