"""Tests run against a real PostgreSQL database that they are free to erase."""

import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, make_url, text
from sqlalchemy.orm import Session

from app.db.session import get_session
from app.main import create_app
from app.services.model_store import ModelStore
from app.services.registry import register_run
from synthetic import build_synthetic_run

BACKEND_DIR = Path(__file__).resolve().parents[1]
TEST_URL = os.environ.get("TEST_DATABASE_URL", "postgresql+psycopg:///wattwise_test")


def alembic_config() -> Config:
    config = Config(BACKEND_DIR / "alembic.ini")
    config.attributes["database_url"] = TEST_URL
    config.attributes["configure_logging"] = False
    return config


def erase(engine) -> None:
    with engine.begin() as connection:
        connection.execute(text("DROP SCHEMA public CASCADE"))
        connection.execute(text("CREATE SCHEMA public"))


@pytest.fixture(scope="session")
def engine():
    # A wrong URL here would destroy real data, so check before touching it.
    if not (make_url(TEST_URL).database or "").endswith("_test"):
        pytest.exit("TEST_DATABASE_URL must name a database ending in _test", 1)
    engine = create_engine(TEST_URL)
    erase(engine)
    yield engine
    erase(engine)
    engine.dispose()


@pytest.fixture
def schema(engine):
    """An up-to-date schema built by the real migrations."""
    command.upgrade(alembic_config(), "head")
    return engine


@pytest.fixture
def session(schema):
    """A session whose changes, including commits, are rolled back afterwards."""
    with schema.connect() as connection:
        transaction = connection.begin()
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()


@pytest.fixture
def app():
    return create_app()


@pytest.fixture
def client(app, session, tmp_path):
    # No test reads the real artifacts unless it asks to.
    app.state.model_store = ModelStore(tmp_path / "no-models")
    app.dependency_overrides[get_session] = lambda: session
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def trained(tmp_path):
    """A report and saved models built from SYNTHETIC readings, for tests only."""
    return build_synthetic_run(tmp_path, "20200101T000000Z", "decision_tree")


@pytest.fixture
def registered(app, client, session, trained):
    """The synthetic run registered, with the app reading its models."""
    report, artifact_dir = trained
    register_run(session, report, artifact_dir)
    app.state.model_store = ModelStore(artifact_dir)
    return report, artifact_dir
