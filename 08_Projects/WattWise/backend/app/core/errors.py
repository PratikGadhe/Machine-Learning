"""Every error leaves the API in one shape:

    {"error": {"code": "...", "message": "...", "details": [...]}}
"""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from psycopg.errors import UndefinedTable
from sqlalchemy.exc import OperationalError, ProgrammingError
from starlette.exceptions import HTTPException

from app.services.errors import NotFound, Unavailable

logger = logging.getLogger(__name__)

_CODES = {404: "not_found", 405: "method_not_allowed", 503: "unavailable"}


def _response(status: int, code: str, message: str, details=None, headers=None):
    body = {"error": {"code": code, "message": message, "details": details or []}}
    return JSONResponse(body, status_code=status, headers=headers)


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, error: RequestValidationError):
        details = [
            {"field": ".".join(str(p) for p in e["loc"]), "message": e["msg"]}
            for e in error.errors()
        ]
        return _response(422, "invalid_request", "The request is not valid.", details)

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, error: HTTPException):
        code = _CODES.get(error.status_code, "error")
        return _response(
            error.status_code, code, str(error.detail), headers=error.headers
        )

    @app.exception_handler(NotFound)
    async def not_found(request: Request, error: NotFound):
        return _response(404, "not_found", str(error))

    @app.exception_handler(Unavailable)
    async def unavailable(request: Request, error: Unavailable):
        return _response(503, "unavailable", str(error))

    @app.exception_handler(OperationalError)
    async def database_down(request: Request, error: OperationalError):
        logger.error("Database error on %s", request.url.path, exc_info=error)
        return _response(503, "unavailable", "The database is not available.")

    # A middleware, not an exception handler: Starlette runs a catch-all handler
    # outside CORS, so the browser could not read the reply and the page would
    # say the API cannot be reached. Call this before adding CORSMiddleware.
    @app.middleware("http")
    async def unexpected(request: Request, call_next):
        try:
            return await call_next(request)
        except Exception as error:
            # The cause goes to the server log, never to the client.
            logger.error("Unhandled error on %s", request.url.path, exc_info=error)
            if isinstance(error, ProgrammingError) and isinstance(
                error.orig, UndefinedTable
            ):
                message = "The database is not set up. Run the migrations."
                return _response(503, "unavailable", message)
            message = "Something went wrong on the server."
            return _response(500, "internal_error", message)
