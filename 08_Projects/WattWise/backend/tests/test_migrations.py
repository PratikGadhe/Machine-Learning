from alembic import command
from sqlalchemy import inspect

from conftest import alembic_config, erase

TABLES = {"training_runs", "models", "predictions", "energy_readings"}


def test_upgrade_downgrade_upgrade_on_an_empty_database(engine):
    erase(engine)
    config = alembic_config()

    command.upgrade(config, "head")
    assert TABLES <= set(inspect(engine).get_table_names())

    command.downgrade(config, "base")
    assert set(inspect(engine).get_table_names()) <= {"alembic_version"}

    command.upgrade(config, "head")
    assert TABLES <= set(inspect(engine).get_table_names())


def test_migrations_match_the_models(schema):
    command.check(alembic_config())  # raises if a migration is missing
