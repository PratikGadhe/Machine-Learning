from datetime import datetime

from sqlalchemy.orm import Session

from app.repositories import predictions as predictions_repository
from app.repositories import readings as readings_repository
from app.schemas.dashboard import (
    ConsumptionPoint,
    HistoricalSummary,
    HourProfilePoint,
    PredictionSummary,
    Summary,
)


def summary(session: Session) -> Summary:
    return Summary(
        historical=HistoricalSummary(**readings_repository.summary(session)._asdict()),
        predictions=PredictionSummary(
            **predictions_repository.summary(session)._asdict()
        ),
    )


def consumption(
    session: Session, unit: str, start: datetime | None, end: datetime | None
) -> list[ConsumptionPoint]:
    rows = readings_repository.grouped(session, unit, start, end)
    return [ConsumptionPoint(**r._asdict()) for r in rows]


def hour_profile(session: Session) -> list[HourProfilePoint]:
    rows = readings_repository.by_hour_of_day(session)
    return [HourProfilePoint(**r._asdict()) for r in rows]
