from sqlalchemy import text
from sqlalchemy.orm import Session


def ping(session: Session) -> None:
    """Raise if the database cannot answer."""
    session.execute(text("SELECT 1"))
