from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.db.models import Prediction


def add(session: Session, prediction: Prediction) -> None:
    session.add(prediction)


def get(session: Session, prediction_id: int) -> Prediction | None:
    return session.get(
        Prediction, prediction_id, options=[joinedload(Prediction.model)]
    )


def find(
    session: Session,
    *,
    model_id: int | None,
    created_from: datetime | None,
    created_to: datetime | None,
    limit: int,
    offset: int,
) -> tuple[list[Prediction], int]:
    """A page of predictions, newest first, and the total that match."""
    conditions = []
    if model_id is not None:
        conditions.append(Prediction.model_id == model_id)
    if created_from is not None:
        conditions.append(Prediction.created_at >= created_from)
    if created_to is not None:
        conditions.append(Prediction.created_at <= created_to)

    total = session.scalar(
        select(func.count()).select_from(Prediction).where(*conditions)
    )
    statement = (
        select(Prediction)
        .options(joinedload(Prediction.model))
        .where(*conditions)
        .order_by(Prediction.created_at.desc(), Prediction.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(session.scalars(statement)), total


def summary(session: Session):
    return session.execute(
        select(
            func.count(Prediction.id).label("total"),
            func.avg(Prediction.predicted_wh).label("average_wh"),
            func.max(Prediction.created_at).label("latest_at"),
        )
    ).one()
