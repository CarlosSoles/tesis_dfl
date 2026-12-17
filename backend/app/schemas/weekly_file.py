from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.db.models import WeeklyFileStatus


class WeeklyFileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    week_iso: str
    version: int
    status: WeeklyFileStatus
    original_filename: str
    file_size_bytes: int
    uploaded_at: datetime
    processed_at: datetime | None
    validation_errors: list[dict] | None


class WeeklyFileUploadResponse(BaseModel):
    weekly_file: WeeklyFileRead
    line_count: int
    order_count: int
    cash_days: int
