from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import RawOrder


def list_by_weekly_file(db: Session, weekly_file_id) -> list[RawOrder]:
    statement = (
        select(RawOrder)
        .where(RawOrder.weekly_file_id == weekly_file_id)
        .order_by(RawOrder.external_order_id)
    )
    return list(db.scalars(statement).all())
