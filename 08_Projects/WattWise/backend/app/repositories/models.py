import uuid

from sqlalchemy import select, update
from sqlalchemy.orm import Session, joinedload

from app.db.models import Model, TrainingRun


def get_selected(session: Session) -> Model | None:
    statement = (
        select(Model).options(joinedload(Model.run)).where(Model.is_selected)
    )
    return session.scalars(statement).one_or_none()


def list_all(session: Session) -> list[Model]:
    statement = select(Model).order_by(Model.created_at.desc(), Model.id)
    return list(session.scalars(statement))


def list_for_run(session: Session, run_id: uuid.UUID) -> list[Model]:
    statement = (
        select(Model).where(Model.run_id == run_id).order_by(Model.cv_rmse, Model.id)
    )
    return list(session.scalars(statement))


def get_run(session: Session, run_id: uuid.UUID) -> TrainingRun | None:
    return session.get(TrainingRun, run_id)


def select_only(session: Session, run_id: uuid.UUID, algorithm: str) -> None:
    """Make one model the selected one."""
    # Clear first: the database allows only one selected row at any moment.
    session.execute(update(Model).where(Model.is_selected).values(is_selected=False))
    session.execute(
        update(Model)
        .where(Model.run_id == run_id, Model.algorithm == algorithm)
        .values(is_selected=True)
    )
