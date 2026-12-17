from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import Date, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class WeeklyFeature(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "weekly_features"

    week_iso: Mapped[str] = mapped_column(String(8), unique=True, nullable=False)
    week_start: Mapped[date] = mapped_column(Date, nullable=False)
    week_end: Mapped[date] = mapped_column(Date, nullable=False)
    features: Mapped[dict] = mapped_column(JSONB, nullable=False)
    target_cash: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    target_week_iso: Mapped[str | None] = mapped_column(String(8), nullable=True)
