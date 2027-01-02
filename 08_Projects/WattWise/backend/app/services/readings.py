"""The historical readings: loading them and reading them back."""

from datetime import datetime

import pandas as pd
from sqlalchemy.orm import Session

from app.repositories import readings as readings_repository
from app.schemas.dashboard import ReadingWindow
from app.services.errors import NotFound
from wattwise_ml.data import INTERVAL
from wattwise_ml.features import N_READINGS


def load_readings(session: Session, df: pd.DataFrame) -> int:
    """Store the readings of a validated dataset. Returns how many were new.

    All rows are committed together, so a failure leaves nothing half loaded.
    """
    rows = [
        {
            "recorded_at": r.date.to_pydatetime(),
            "appliances_wh": int(r.Appliances),
            "lights_wh": int(r.lights),
        }
        for r in df[["date", "Appliances", "lights"]].itertuples(index=False)
    ]
    before = readings_repository.count(session)
    readings_repository.insert_missing(session, rows)
    added = readings_repository.count(session) - before
    session.commit()
    return added


def window(session: Session, at: datetime) -> ReadingWindow:
    """The six readings before ``at``, and what was measured at ``at``."""
    step = INTERVAL.to_pytimedelta()
    rows = readings_repository.between(session, at - N_READINGS * step, at)
    values = {r.recorded_at: r.appliances_wh for r in rows}
    previous = [values.get(at - k * step) for k in range(1, N_READINGS + 1)]
    if None in previous:
        raise NotFound("There is no full hour of historical readings before that time.")
    return ReadingWindow(
        target_time=at, readings=previous, actual_wh=values.get(at)
    )
