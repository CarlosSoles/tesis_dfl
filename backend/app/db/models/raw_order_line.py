from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import Date, ForeignKey, Integer, Numeric, String, UniqueConstraint, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class RawOrderLine(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "raw_order_lines"
    __table_args__ = (
        UniqueConstraint(
            "weekly_file_id",
            "external_order_id",
            "line_number",
            name="uq_raw_order_lines_order_line",
        ),
    )

    weekly_file_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("weekly_files.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    external_order_id: Mapped[str] = mapped_column(String(64), nullable=False)
    line_number: Mapped[int] = mapped_column(Integer, nullable=False)
    client: Mapped[str | None] = mapped_column(String(150), nullable=True)
    category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    supplier: Mapped[str | None] = mapped_column(String(150), nullable=True)
    material: Mapped[str | None] = mapped_column(String(255), nullable=True)
    order_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    required_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    lead_time_days: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    deferred_days: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    payment_terms: Mapped[str | None] = mapped_column(String(50), nullable=True)
    cost: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    sale_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    margin: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    quantity: Mapped[Decimal | None] = mapped_column(Numeric(14, 4), nullable=True)
    unit: Mapped[str | None] = mapped_column(String(20), nullable=True)
    raw_payload: Mapped[dict] = mapped_column(JSONB, nullable=False)
