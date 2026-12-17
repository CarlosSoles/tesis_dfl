from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class CashPredictionResponse(BaseModel):
    week_iso: str
    target_week_iso: str
    target: str
    cash_projection: float
    model_id: str
    model_version: int
    generated_at: datetime


class PlanningContextResponse(BaseModel):
    feature_week_iso: str
    target_week_iso: str
    features_available: bool
    target_file_available: bool
    target_order_count: int
    model_id: str | None
    model_version: int | None


class ModelInfoResponse(BaseModel):
    registry_id: UUID | None = None
    model_id: str
    version: int
    target: str
    features: list[str]
    alpha: float
    delta: float
    trained_until: str | None
    validation_total_cost: float | None


class ModelVersionRead(BaseModel):
    id: UUID
    model_id: str
    version: int
    path: str
    checksum: str
    target: str
    alpha: float | None
    delta: float | None
    trained_until: str | None
    validation_total_cost: float | None
    is_active: bool
    created_at: datetime
