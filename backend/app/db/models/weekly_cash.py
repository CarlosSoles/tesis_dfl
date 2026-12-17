from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Numeric, UniqueConstraint, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.models.mixins import UUIDPrimaryKeyMixin


class WeeklyCash(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "weekly_cash"
    __table_args__ = (
        UniqueConstraint("weekly_file_id", "cash_date", name="uq_weekly_cash_file_date"),
    )

    weekly_file_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("weekly_files.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    cash_date: Mapped[date] = mapped_column(Date, nullable=False)
    cash_balance: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    accounts_receivable: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    accounts_payable: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
