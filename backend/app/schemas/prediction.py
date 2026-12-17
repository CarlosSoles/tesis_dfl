from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class CashPredictionResponse(BaseModel):
    week_iso: str
    target_week_iso: str
    target: str
    cash_projection: float
    model_id: str
    model_version: int
    generated_at: datetime


class ModelInfoResponse(BaseModel):
    model_id: str
    version: int
    target: str
    features: list[str]
    alpha: float
    delta: float
    trained_until: str | None
    validation_total_cost: float | None
