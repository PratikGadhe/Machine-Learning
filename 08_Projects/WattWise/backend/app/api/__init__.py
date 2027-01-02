"""HTTP routes, version 1."""

from fastapi import APIRouter

from . import dashboard, health, models, predictions, readings

router = APIRouter(prefix="/api/v1")
for module in (health, predictions, dashboard, readings, models):
    router.include_router(module.router)
