"""Keeps the selected model in memory."""

import logging
from pathlib import Path

from sqlalchemy.orm import Session

from app.db.models import Model
from app.repositories import models as models_repository
from app.services.errors import Unavailable
from wattwise_ml.data import sha256_of
from wattwise_ml.inference import load_model

logger = logging.getLogger(__name__)


class ModelStore:
    def __init__(self, artifact_dir: Path):
        self.artifact_dir = Path(artifact_dir)
        self._cache: tuple[str, object] | None = None

    def current(self, session: Session) -> tuple[Model, object]:
        """The selected model's database row and loaded pipeline."""
        row = models_repository.get_selected(session)
        if row is None:
            raise Unavailable("No model is registered and selected.")
        # Keyed by checksum, so selecting another model takes effect at once.
        cache = self._cache
        if cache is None or cache[0] != row.artifact_sha256:
            cache = (row.artifact_sha256, self._load(row))
            self._cache = cache
        return row, cache[1]

    def _load(self, row: Model):
        stored = Path(row.artifact_path)
        # Only the names are used, so a stored path cannot leave artifact_dir.
        path = self.artifact_dir / stored.parent.name / stored.name
        try:
            if sha256_of(path) != row.artifact_sha256:
                raise ValueError("checksum differs from the registered model")
            return load_model(path.parent, path.stem)
        except Exception as error:
            logger.error("Cannot load model %s", path, exc_info=error)
            raise Unavailable("The selected model cannot be loaded.") from error
