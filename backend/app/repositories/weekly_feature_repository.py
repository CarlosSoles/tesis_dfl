from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import WeeklyFeature


def get_by_week(db: Session, week_iso: str) -> WeeklyFeature | None:
    return db.scalar(select(WeeklyFeature).where(WeeklyFeature.week_iso == week_iso))
