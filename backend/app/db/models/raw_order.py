from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import Date, ForeignKey, Numeric, String, UniqueConstraint, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class RawOrder(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "raw_orders"
    __table_args__ = (
        UniqueConstraint("weekly_file_id", "external_order_id", name="uq_raw_orders_file_order"),
    )

    weekly_file_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("weekly_files.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    external_order_id: Mapped[str] = mapped_column(String(64), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    supplier: Mapped[str | None] = mapped_column(String(150), nullable=True)
    order_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    required_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    cost: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    sale_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    margin: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    payment_terms: Mapped[str | None] = mapped_column(String(100), nullable=True)
    raw_payload: Mapped[dict] = mapped_column(JSONB, nullable=False)
