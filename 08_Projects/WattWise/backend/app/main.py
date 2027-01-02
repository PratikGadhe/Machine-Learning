"""Application entry point: uvicorn app.main:app"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.api import router
from app.core.config import get_settings
from app.core.errors import register_error_handlers
from app.db.session import get_engine
from app.services.model_store import ModelStore

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load the model before the first request. The app still starts without one,
    # and /health and POST /predictions say why it cannot forecast.
    try:
        with Session(get_engine()) as session:
            app.state.model_store.current(session)
    except Exception:
        logger.warning("No model loaded at startup", exc_info=True)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="WattWise API", version="0.1.0", lifespan=lifespan)
    app.state.model_store = ModelStore(settings.model_artifact_dir)
    # Before CORS, so that CORS wraps the error replies too.
    register_error_handlers(app)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    app.include_router(router)
    return app


app = create_app()
