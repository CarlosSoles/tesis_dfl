from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import PlanItem, PurchasePlan


def get_by_id(db: Session, plan_id: UUID) -> PurchasePlan | None:
    return db.get(PurchasePlan, plan_id)


def list_plans(db: Session, *, limit: int = 50, offset: int = 0) -> list[PurchasePlan]:
    statement = (
        select(PurchasePlan).order_by(PurchasePlan.created_at.desc()).limit(limit).offset(offset)
    )
    return list(db.scalars(statement).all())


def list_items(db: Session, plan_id: UUID) -> list[PlanItem]:
    statement = (
        select(PlanItem).where(PlanItem.plan_id == plan_id).order_by(PlanItem.external_order_id)
    )
    return list(db.scalars(statement).all())
