from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.db.models import DecisionType, PlanAction, PlanStatus


class PlanCreateRequest(BaseModel):
    feature_week_iso: str = Field(pattern=r"^\d{4}-S\d{2}$")


class PlanItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    raw_order_id: UUID
    external_order_id: str
    original_action: PlanAction | None
    action: PlanAction
    cost: float
    sale_amount: float
    margin: float
    selected: bool
    reason: str | None


class PurchasePlanRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    feature_week_iso: str
    target_week_iso: str
    weekly_file_id: UUID
    cash_projection: float
    sobrecosto_estimado: float
    margen_no_realizado_estimado: float
    costo_total_estimado: float
    nivel_atencion: float | None
    original_sobrecosto_estimado: float | None
    original_margen_no_realizado_estimado: float | None
    original_costo_total_estimado: float | None
    original_nivel_atencion: float | None
    adjusted_at: datetime | None
    status: PlanStatus
    model_version: int
    created_by: UUID
    created_at: datetime
    updated_at: datetime


class PurchasePlanDetail(PurchasePlanRead):
    items: list[PlanItemRead]


class PlanDecisionRequest(BaseModel):
    decision: DecisionType
    comment: str | None = None


class PlanItemAdjustment(BaseModel):
    item_id: UUID
    action: PlanAction


class PlanAdjustmentRequest(BaseModel):
    items: list[PlanItemAdjustment] = Field(min_length=1)
