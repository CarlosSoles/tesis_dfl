from __future__ import annotations

import enum
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class PlanStatus(enum.StrEnum):
    DRAFT = "draft"
    APPROVED = "approved"
    ADJUSTED = "adjusted"
    REJECTED = "rejected"


class PlanAction(enum.StrEnum):
    COMPRAR = "comprar"
    FINANCIAR = "financiar"
    POSTERGAR = "postergar"


PLAN_ACTION_ENUM = Enum(
    PlanAction,
    name="plan_action",
    values_callable=lambda enum_cls: [member.value for member in enum_cls],
)


class DecisionType(enum.StrEnum):
    APPROVED = "approved"
    ADJUSTED = "adjusted"
    REJECTED = "rejected"


class PurchasePlan(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "purchase_plans"

    feature_week_iso: Mapped[str] = mapped_column(String(8), nullable=False, index=True)
    target_week_iso: Mapped[str] = mapped_column(String(8), nullable=False, index=True)
    weekly_file_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("weekly_files.id", ondelete="RESTRICT"),
        nullable=False,
    )
    cash_projection: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    sobrecosto_estimado: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    margen_no_realizado_estimado: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    costo_total_estimado: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    nivel_atencion: Mapped[Decimal | None] = mapped_column(Numeric(6, 4), nullable=True)
    original_sobrecosto_estimado: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2), nullable=True
    )
    original_margen_no_realizado_estimado: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2), nullable=True
    )
    original_costo_total_estimado: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2), nullable=True
    )
    original_nivel_atencion: Mapped[Decimal | None] = mapped_column(Numeric(6, 4), nullable=True)
    adjusted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[PlanStatus] = mapped_column(
        Enum(
            PlanStatus,
            name="plan_status",
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        default=PlanStatus.DRAFT,
        nullable=False,
    )
    model_version: Mapped[int] = mapped_column(Integer, nullable=False)
    created_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )


class PlanItem(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "plan_items"
    __table_args__ = (UniqueConstraint("plan_id", "raw_order_id", name="uq_plan_items_plan_order"),)

    plan_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("purchase_plans.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    raw_order_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("raw_orders.id", ondelete="CASCADE"),
        nullable=False,
    )
    external_order_id: Mapped[str] = mapped_column(String(64), nullable=False)
    original_action: Mapped[PlanAction | None] = mapped_column(
        PLAN_ACTION_ENUM,
        nullable=True,
    )
    action: Mapped[PlanAction] = mapped_column(
        PLAN_ACTION_ENUM,
        nullable=False,
    )
    cost: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    sale_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    margin: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    selected: Mapped[bool] = mapped_column(Boolean, nullable=False)
    reason: Mapped[str | None] = mapped_column(String(255), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


class BuyerDecision(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "buyer_decisions"

    plan_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("purchase_plans.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    decision: Mapped[DecisionType] = mapped_column(
        Enum(
            DecisionType,
            name="buyer_decision",
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
