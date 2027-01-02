from fastapi import APIRouter

from app.api.dependencies import ModelStoreDep, SessionDep
from app.schemas.models import Comparison, ModelSummary, SelectedModel
from app.services import models as service

router = APIRouter(prefix="/models", tags=["models"])


@router.get("", response_model=list[ModelSummary])
def list_models(session: SessionDep):
    return service.list_models(session)


@router.get("/comparison", response_model=Comparison)
def comparison(session: SessionDep):
    return service.comparison(session)


@router.get("/selected", response_model=SelectedModel)
def selected(session: SessionDep, store: ModelStoreDep):
    return service.selected(session, store)
