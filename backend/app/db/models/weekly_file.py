from __future__ import annotations

import enum
import uuid
from datetime import date, datetime

from sqlalchemy import (
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class WeeklyFileStatus(enum.StrEnum):
    UPLOADED = "uploaded"
    VALIDATED = "validated"
    REJECTED = "rejected"
    PROCESSED = "processed"


class WeeklyFile(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "weekly_files"
    __table_args__ = (
        UniqueConstraint("week_iso", "version", name="uq_weekly_files_week_version"),
        UniqueConstraint("content_hash", name="uq_weekly_files_hash"),
    )

    week_iso: Mapped[str] = mapped_column(String(8), nullable=False, index=True)
    week_start: Mapped[date] = mapped_column(Date, nullable=False)
    week_end: Mapped[date] = mapped_column(Date, nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    storage_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    status: Mapped[WeeklyFileStatus] = mapped_column(
        Enum(
            WeeklyFileStatus,
            name="weekly_file_status",
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        default=WeeklyFileStatus.UPLOADED,
        nullable=False,
    )
    validation_errors: Mapped[list[dict] | None] = mapped_column(JSONB, nullable=True)
    uploaded_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
