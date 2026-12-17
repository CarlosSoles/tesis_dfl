from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, Date, DateTime, Integer, Numeric, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.models.mixins import UUIDPrimaryKeyMixin


class ModelRegistry(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "model_registry"
    __table_args__ = (
        UniqueConstraint("model_id", "version", name="uq_model_registry_model_version"),
    )

    model_id: Mapped[str] = mapped_column(String(64), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    path: Mapped[str] = mapped_column(String(500), nullable=False)
    checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    target: Mapped[str] = mapped_column(String(64), nullable=False)
    alpha: Mapped[Decimal | None] = mapped_column(Numeric(12, 4), nullable=True)
    delta: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    trained_until: Mapped[date | None] = mapped_column(Date, nullable=True)
    validation_total_cost: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    metrics: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
