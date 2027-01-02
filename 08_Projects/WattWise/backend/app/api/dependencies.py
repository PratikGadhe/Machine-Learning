from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.db.session import get_session
from app.services.model_store import ModelStore


def get_model_store(request: Request) -> ModelStore:
    return request.app.state.model_store


SessionDep = Annotated[Session, Depends(get_session)]
ModelStoreDep = Annotated[ModelStore, Depends(get_model_store)]
