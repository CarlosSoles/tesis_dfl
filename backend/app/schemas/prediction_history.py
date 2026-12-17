from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class CashPredictionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    feature_week_iso: str
    target_week_iso: str
    target: str
    cash_projection: float
    model_id: str
    model_version: int
    created_by: UUID
    created_at: datetime
