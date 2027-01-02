from typing import Annotated

from fastapi import APIRouter, Path, Query
from pydantic import AwareDatetime

from app.api.dependencies import ModelStoreDep, SessionDep
from app.schemas.predictions import PredictionOut, PredictionPage, PredictionRequest
from app.services import predictions as service

router = APIRouter(prefix="/predictions", tags=["predictions"])

MAX_ID = 2**63 - 1


@router.post("", response_model=PredictionOut, status_code=201)
def create_prediction(
    request: PredictionRequest, session: SessionDep, store: ModelStoreDep
):
    return service.create(session, store, request)


@router.get("", response_model=PredictionPage)
def list_predictions(
    session: SessionDep,
    model_id: Annotated[int | None, Query(ge=1, le=2**31 - 1)] = None,
    created_from: AwareDatetime | None = None,
    created_to: AwareDatetime | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=MAX_ID)] = 0,
):
    return service.history(
        session,
        model_id=model_id,
        created_from=created_from,
        created_to=created_to,
        limit=limit,
        offset=offset,
    )


@router.get("/{prediction_id}", response_model=PredictionOut)
def get_prediction(
    prediction_id: Annotated[int, Path(ge=1, le=MAX_ID)], session: SessionDep
):
    return service.get(session, prediction_id)
