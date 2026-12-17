from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import CashPrediction


def list_predictions(
    db: Session,
    *,
    week_iso: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[CashPrediction]:
    statement = select(CashPrediction)
    if week_iso:
        statement = statement.where(CashPrediction.feature_week_iso == week_iso)
    statement = statement.order_by(CashPrediction.created_at.desc()).limit(limit).offset(offset)
    return list(db.scalars(statement).all())
