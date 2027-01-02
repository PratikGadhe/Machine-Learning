from datetime import datetime

from pydantic import BaseModel


class HistoricalSummary(BaseModel):
    """The 2016 dataset. Not live consumption."""

    readings: int
    average_wh: float | None
    minimum_wh: int | None
    maximum_wh: int | None
    start: datetime | None
    end: datetime | None


class PredictionSummary(BaseModel):
    """Forecasts made by users of this application."""

    total: int
    average_wh: float | None
    latest_at: datetime | None


class Summary(BaseModel):
    historical: HistoricalSummary
    predictions: PredictionSummary


class ConsumptionPoint(BaseModel):
    period_start: datetime
    total_wh: int
    average_wh: float
    readings: int  # fewer than a full period means a partial total


class HourProfilePoint(BaseModel):
    hour: int
    average_wh: float


class ReadingWindow(BaseModel):
    target_time: datetime
    readings: list[int]  # most recent first, ready for POST /predictions
    actual_wh: int | None
