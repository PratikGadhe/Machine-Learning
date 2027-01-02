"""Copy a training report into the database. The report is the source of truth."""

import json
import uuid
from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session

from app.db.models import Model, TrainingRun
from app.repositories import models as models_repository
from app.services.errors import RegistrationError
from wattwise_ml.inference import ArtifactError, load_model

METRICS = ("mae", "mse", "rmse", "r2")


def run_uuid(run_id: str) -> uuid.UUID:
    """The same training run always gets the same database ID."""
    return uuid.uuid5(uuid.NAMESPACE_URL, f"wattwise:run:{run_id}")


def _verify_artifacts(report: dict, artifact_dir: Path) -> None:
    directory = artifact_dir / report["run_id"]
    for key, entry in report["models"].items():
        try:
            metadata = json.loads((directory / "metadata.json").read_text())
            if metadata["models"][key]["sha256"] != entry["artifact"]["sha256"]:
                raise RegistrationError(f"'{key}' differs from the report.")
            load_model(directory, key)
        except (ArtifactError, OSError, KeyError) as error:
            raise RegistrationError(
                f"Cannot use the saved model '{key}': {error}. "
                "Rebuild with: python -m wattwise_ml.train"
            ) from error


def _model_row(run_id: uuid.UUID, key: str, entry: dict) -> Model:
    metrics = {f"{p}_{m}": entry[p][m] for p in ("cv", "test") for m in METRICS}
    return Model(
        run_id=run_id,
        name=entry["name"],
        algorithm=key,
        version=entry["version"],
        cv_rmse_std=entry["cv"]["rmse_std"],
        fit_seconds=entry["fit_seconds"],
        hyperparameters=entry["hyperparameters"],
        artifact_path=entry["artifact"]["path"],
        artifact_sha256=entry["artifact"]["sha256"],
        **metrics,
    )


def register_run(session: Session, report: dict, artifact_dir: Path) -> bool:
    """Store a run and select its chosen model. Returns False if already stored."""
    if report.get("quick_run"):
        raise RegistrationError("A --quick run is a wiring check, not a result.")
    _verify_artifacts(report, artifact_dir)

    run_id = run_uuid(report["run_id"])
    is_new = models_repository.get_run(session, run_id) is None
    if is_new:
        split = {
            k: datetime.fromisoformat(report["split"][k])
            for k in ("train_start", "train_end", "test_start", "test_end")
        }
        session.add(
            TrainingRun(
                id=run_id,
                dataset_name=report["dataset"]["name"],
                dataset_sha256=report["dataset"]["sha256"],
                feature_names=report["feature_names"],
                library_versions=report["library_versions"],
                baseline_metrics=report["baselines"],
                **split,
            )
        )
        session.flush()
        session.add_all(
            [_model_row(run_id, k, e) for k, e in report["models"].items()]
        )
        session.flush()

    models_repository.select_only(session, run_id, report["selection"]["selected"])
    session.commit()
    return is_new
