from sqlalchemy import text
from sqlalchemy.orm import Session


def ping(session: Session) -> None:
    """Raise if the database cannot answer or has not been migrated."""
    session.execute(text("SELECT 1 FROM models LIMIT 1"))
