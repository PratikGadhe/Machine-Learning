import logging

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.repositories import health as health_repository
from app.services.errors import Unavailable
from app.services.model_store import ModelStore

logger = logging.getLogger(__name__)


def database_is_up(session: Session) -> bool:
    try:
        health_repository.ping(session)
    except SQLAlchemyError:
        logger.warning("Database health check failed", exc_info=True)
        return False
    return True


def model_is_ready(session: Session, store: ModelStore) -> bool:
    try:
        store.current(session)
    except (Unavailable, SQLAlchemyError):
        return False
    return True
