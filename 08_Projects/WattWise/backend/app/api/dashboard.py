from typing import Literal

from fastapi import APIRouter
from pydantic import NaiveDatetime

from app.api.dependencies import SessionDep
from app.schemas.dashboard import ConsumptionPoint, HourProfilePoint, Summary
from app.services import dashboard as service

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=Summary)
def summary(session: SessionDep):
    return service.summary(session)


@router.get("/consumption", response_model=list[ConsumptionPoint])
def consumption(
    session: SessionDep,
    interval: Literal["hour", "day"] = "day",
    start: NaiveDatetime | None = None,
    end: NaiveDatetime | None = None,
):
    return service.consumption(session, interval, start, end)


@router.get("/hour-profile", response_model=list[HourProfilePoint])
def hour_profile(session: SessionDep):
    return service.hour_profile(session)
