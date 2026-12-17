from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.models.mixins import UUIDPrimaryKeyMixin


class CashPrediction(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "cash_predictions"

    feature_week_iso: Mapped[str] = mapped_column(String(8), nullable=False, index=True)
    target_week_iso: Mapped[str] = mapped_column(String(8), nullable=False, index=True)
    target: Mapped[str] = mapped_column(String(64), nullable=False)
    cash_projection: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    model_id: Mapped[str] = mapped_column(String(64), nullable=False)
    model_version: Mapped[int] = mapped_column(Integer, nullable=False)
    created_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
