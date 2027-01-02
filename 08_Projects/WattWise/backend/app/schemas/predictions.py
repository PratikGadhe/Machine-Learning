from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, NaiveDatetime, field_validator

from wattwise_ml.features import MAX_READING_WH, N_READINGS

Reading = Annotated[float, Field(ge=0, le=MAX_READING_WH, allow_inf_nan=False)]


def on_ten_minutes(value: datetime) -> datetime:
    if value.minute % 10 or value.second or value.microsecond:
        raise ValueError("Time must be on a 10-minute boundary.")
    return value


class PredictionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    readings: list[Reading] = Field(
        min_length=N_READINGS,
        max_length=N_READINGS,
        description="Appliance Wh for the six previous intervals, most recent first.",
    )
    target_time: NaiveDatetime = Field(
        description="Start of the interval to forecast, local time without a zone."
    )
    source: Literal["manual", "history"] = "manual"

    _boundary = field_validator("target_time")(on_ten_minutes)


class ModelRef(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    algorithm: str
    version: str


class PredictionOut(BaseModel):
    id: int
    predicted_wh: float
    unit: Literal["Wh"] = "Wh"
    interval_minutes: int = 10
    target_time: datetime
    readings: list[float]
    source: str
    warnings: list[str]
    model: ModelRef
    created_at: datetime


class PredictionPage(BaseModel):
    items: list[PredictionOut]
    total: int
    limit: int
    offset: int
