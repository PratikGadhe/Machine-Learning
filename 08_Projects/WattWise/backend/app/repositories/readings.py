from datetime import datetime

from sqlalchemy import Integer, cast, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.models import EnergyReading

BATCH_SIZE = 5000


def count(session: Session) -> int:
    return session.scalar(select(func.count()).select_from(EnergyReading))


def insert_missing(session: Session, rows: list[dict]) -> None:
    """Insert readings, leaving any timestamp that already exists untouched."""
    statement = insert(EnergyReading).on_conflict_do_nothing(
        index_elements=[EnergyReading.recorded_at]
    )
    for start in range(0, len(rows), BATCH_SIZE):
        session.execute(statement, rows[start : start + BATCH_SIZE])


def between(session: Session, first: datetime, last: datetime):
    """Readings with first <= time <= last, oldest first."""
    statement = (
        select(EnergyReading)
        .where(EnergyReading.recorded_at.between(first, last))
        .order_by(EnergyReading.recorded_at)
    )
    return list(session.scalars(statement))


def summary(session: Session):
    wh = EnergyReading.appliances_wh
    return session.execute(
        select(
            func.count().label("readings"),
            func.avg(wh).label("average_wh"),
            func.min(wh).label("minimum_wh"),
            func.max(wh).label("maximum_wh"),
            func.min(EnergyReading.recorded_at).label("start"),
            func.max(EnergyReading.recorded_at).label("end"),
        ).select_from(EnergyReading)
    ).one()


def grouped(
    session: Session, unit: str, start: datetime | None, end: datetime | None
):
    """Totals per hour or day."""
    period = func.date_trunc(unit, EnergyReading.recorded_at).label("period_start")
    statement = select(
        period,
        func.sum(EnergyReading.appliances_wh).label("total_wh"),
        func.avg(EnergyReading.appliances_wh).label("average_wh"),
        func.count().label("readings"),
    ).group_by(period).order_by(period)
    if start is not None:
        statement = statement.where(EnergyReading.recorded_at >= start)
    if end is not None:
        statement = statement.where(EnergyReading.recorded_at <= end)
    return session.execute(statement).all()


def by_hour_of_day(session: Session):
    hour = cast(func.extract("hour", EnergyReading.recorded_at), Integer).label("hour")
    statement = (
        select(hour, func.avg(EnergyReading.appliances_wh).label("average_wh"))
        .group_by(hour)
        .order_by(hour)
    )
    return session.execute(statement).all()
