"""Register a training run in the database. Safe to run again.

Usage, from WattWise/: python backend/scripts/register_models.py [--run RUN_ID]
"""

import argparse
import json
import sys

from sqlalchemy.orm import Session

from app.core.config import PROJECT_ROOT, get_settings
from app.db.session import get_engine
from app.services.errors import RegistrationError
from app.services.registry import register_run


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", help="run ID under reports/ (default: the newest)")
    args = parser.parse_args()

    reports = PROJECT_ROOT / "reports"
    runs = sorted(p.parent.name for p in reports.glob("*/report.json"))
    run_id = args.run or (runs[-1] if runs else None)
    if run_id not in runs:
        sys.exit("No such report. Train first: python -m wattwise_ml.train")
    report = json.loads((reports / run_id / "report.json").read_text())

    with Session(get_engine()) as session:
        try:
            is_new = register_run(session, report, get_settings().model_artifact_dir)
        except RegistrationError as error:
            sys.exit(str(error))
    state = "registered" if is_new else "was already registered"
    print(f"Run {run_id} {state}. Selected: {report['selection']['selected']}")


if __name__ == "__main__":
    main()
