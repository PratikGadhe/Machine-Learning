"""Start the API for the end-to-end tests on a database it is free to erase.

Playwright runs this. It migrates an empty database, loads the historical
readings, registers the newest trained run and serves on port 8001.
"""

import os
import sys

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, make_url, text

URL = os.environ.get("E2E_DATABASE_URL", "postgresql+psycopg:///wattwise_e2e")
PORT = 8001
WEB_ORIGIN = "http://localhost:5174"


def main() -> None:
    # A wrong URL here would destroy real data, so check before touching it.
    if not (make_url(URL).database or "").endswith("_e2e"):
        sys.exit("E2E_DATABASE_URL must name a database ending in _e2e")
    # Set before the application reads its settings.
    os.environ["DATABASE_URL"] = URL
    os.environ["CORS_ORIGINS"] = f'["{WEB_ORIGIN}"]'

    import uvicorn

    import load_readings
    import register_models
    from app.core.config import PROJECT_ROOT
    from app.main import create_app

    engine = create_engine(URL)
    with engine.begin() as connection:
        connection.execute(text("DROP SCHEMA public CASCADE"))
        connection.execute(text("CREATE SCHEMA public"))
    engine.dispose()

    config = Config(PROJECT_ROOT / "backend" / "alembic.ini")
    config.attributes["configure_logging"] = False
    command.upgrade(config, "head")
    load_readings.main()
    sys.argv = sys.argv[:1]  # register the newest run
    register_models.main()
    uvicorn.run(create_app(), port=PORT, log_level="warning")


if __name__ == "__main__":
    main()
