from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import AfterValidator, NaiveDatetime

from app.api.dependencies import SessionDep
from app.schemas.dashboard import ReadingWindow
from app.schemas.predictions import on_ten_minutes
from app.services import readings as service

router = APIRouter(prefix="/readings", tags=["readings"])


def _sensible_year(value):
    if not 1900 <= value.year <= 2200:
        raise ValueError("Year must be between 1900 and 2200.")
    return value


@router.get("/window", response_model=ReadingWindow)
def window(
    session: SessionDep,
    at: Annotated[
        NaiveDatetime,
        AfterValidator(on_ten_minutes),
        AfterValidator(_sensible_year),
        Query(),
    ],
):
    return service.window(session, at)
