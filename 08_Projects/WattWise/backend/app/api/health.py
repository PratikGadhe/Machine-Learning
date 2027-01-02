from fastapi import APIRouter, Response

from app.api.dependencies import ModelStoreDep, SessionDep
from app.schemas.health import Health
from app.services.health import database_is_up, model_is_ready

router = APIRouter(tags=["health"])


@router.get("/health", response_model=Health, responses={503: {"model": Health}})
def health(response: Response, session: SessionDep, store: ModelStoreDep) -> Health:
    database = database_is_up(session)
    model = database and model_is_ready(session, store)
    if not (database and model):
        response.status_code = 503
    return Health(
        status="ok" if database and model else "degraded",
        database="ok" if database else "unavailable",
        model="ok" if model else "unavailable",
    )
