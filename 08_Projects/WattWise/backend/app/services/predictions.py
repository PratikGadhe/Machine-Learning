"""Make, store and read forecasts."""

from datetime import datetime

from sqlalchemy.orm import Session

from app.db.models import Prediction
from app.repositories import predictions as predictions_repository
from app.schemas.predictions import (
    ModelRef,
    PredictionOut,
    PredictionPage,
    PredictionRequest,
)
from app.services.errors import NotFound
from app.services.model_store import ModelStore
from wattwise_ml.inference import forecast

# The range of appliance readings in the training dataset.
OBSERVED_MIN_WH = 10
OBSERVED_MAX_WH = 1080


def range_warnings(readings: list[float]) -> list[str]:
    if all(OBSERVED_MIN_WH <= r <= OBSERVED_MAX_WH for r in readings):
        return []
    return [
        f"Some readings are outside {OBSERVED_MIN_WH} to {OBSERVED_MAX_WH} Wh, the "
        "range the model learned from. The forecast may be unreliable."
    ]


def _present(row: Prediction) -> PredictionOut:
    readings = row.input_data["readings"]
    return PredictionOut(
        id=row.id,
        predicted_wh=row.predicted_wh,
        target_time=row.target_time,
        readings=readings,
        source=row.input_data["source"],
        warnings=range_warnings(readings),
        model=ModelRef.model_validate(row.model),
        created_at=row.created_at,
    )


def create(
    session: Session, store: ModelStore, request: PredictionRequest
) -> PredictionOut:
    model_row, pipeline = store.current(session)
    row = Prediction(
        model=model_row,
        target_time=request.target_time,
        input_data={"readings": request.readings, "source": request.source},
        predicted_wh=forecast(pipeline, request.readings, request.target_time),
    )
    predictions_repository.add(session, row)
    session.commit()
    return _present(row)


def get(session: Session, prediction_id: int) -> PredictionOut:
    row = predictions_repository.get(session, prediction_id)
    if row is None:
        raise NotFound(f"Prediction {prediction_id} does not exist.")
    return _present(row)


def history(
    session: Session,
    *,
    model_id: int | None,
    created_from: datetime | None,
    created_to: datetime | None,
    limit: int,
    offset: int,
) -> PredictionPage:
    rows, total = predictions_repository.find(
        session,
        model_id=model_id,
        created_from=created_from,
        created_to=created_to,
        limit=limit,
        offset=offset,
    )
    return PredictionPage(
        items=[_present(r) for r in rows], total=total, limit=limit, offset=offset
    )
