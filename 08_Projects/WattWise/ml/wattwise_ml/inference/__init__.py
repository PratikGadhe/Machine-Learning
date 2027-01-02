"""Save, load and use trained models.

Joblib files can run code when loaded. Only load files this project wrote: the
checksum and library version are checked before anything is unpickled.
"""

import json
from pathlib import Path

import joblib
import sklearn

from wattwise_ml.data import sha256_of
from wattwise_ml.evaluate import predict_wh
from wattwise_ml.features import FEATURE_NAMES, features_from_window

METADATA_NAME = "metadata.json"


class ArtifactError(RuntimeError):
    """The artifact is missing, altered or incompatible."""


def save_model(model, directory: Path, key: str) -> dict:
    """Write one pipeline and return its file name, checksum and size."""
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{key}.joblib"
    joblib.dump(model, path, compress=3)
    return {"file": path.name, "sha256": sha256_of(path), "bytes": path.stat().st_size}


def write_metadata(directory: Path, metadata: dict) -> None:
    (directory / METADATA_NAME).write_text(json.dumps(metadata, indent=2))


def load_model(directory: Path, key: str):
    """Return the pipeline for ``key`` after verifying it."""
    directory = Path(directory)
    try:
        metadata = json.loads((directory / METADATA_NAME).read_text())
        entry = metadata["models"][key]
    except (FileNotFoundError, KeyError) as error:
        raise ArtifactError(f"No metadata for '{key}' in {directory}") from error

    if metadata["library_versions"]["scikit-learn"] != sklearn.__version__:
        raise ArtifactError(
            f"Model was saved with scikit-learn "
            f"{metadata['library_versions']['scikit-learn']}, "
            f"this is {sklearn.__version__}."
        )
    if metadata["feature_names"] != FEATURE_NAMES:
        raise ArtifactError("Model was trained on a different feature list.")

    path = directory / entry["file"]
    if not path.is_file() or sha256_of(path) != entry["sha256"]:
        raise ArtifactError(f"{path} is missing or does not match its checksum.")
    return joblib.load(path)


def forecast(model, previous_wh, target_time) -> float:
    """Forecast Wh for one interval. ``previous_wh`` is ordered t-1 to t-6."""
    X = features_from_window(previous_wh, target_time)
    return float(predict_wh(model, X)[0])
