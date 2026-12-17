from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import User, WeeklyFile, WeeklyFileStatus
from app.repositories.weekly_file_repository import (
    get_by_hash,
    get_max_version,
)
from app.services.weekly_file_persistence import persist_weekly_data
from app.services.weekly_file_validation import validate_weekly_file


class WeeklyFileValidationError(Exception):
    def __init__(self, errors: list[str]) -> None:
        super().__init__("Archivo semanal inválido")
        self.errors = errors


class WeeklyFileConflictError(Exception):
    pass


class WeeklyFileTooLargeError(Exception):
    pass


@dataclass
class WeeklyFileUploadResult:
    weekly_file: WeeklyFile
    line_count: int
    order_count: int
    cash_days: int


def create_weekly_file(
    db: Session,
    *,
    content: bytes,
    filename: str,
    week_iso: str,
    user: User,
) -> WeeklyFileUploadResult:
    settings = get_settings()
    safe_name = Path(filename or "archivo.xlsx").name
    if not safe_name.lower().endswith(".xlsx"):
        raise WeeklyFileValidationError(["Solo se admite un archivo .xlsx."])
    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise WeeklyFileTooLargeError(
            f"El archivo supera el límite de {settings.max_upload_mb} MB."
        )
    if not content:
        raise WeeklyFileValidationError(["El archivo está vacío."])

    try:
        validation = validate_weekly_file(content, week_iso)
    except ValueError as exc:
        raise WeeklyFileValidationError([str(exc)]) from None
    if not validation.is_valid:
        raise WeeklyFileValidationError(validation.errors)

    content_hash = hashlib.sha256(content).hexdigest()
    if get_by_hash(db, content_hash) is not None:
        raise WeeklyFileConflictError("El archivo ya fue cargado anteriormente.")

    version = get_max_version(db, week_iso) + 1
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    target = upload_dir / f"{uuid.uuid4().hex}.xlsx"
    target.write_bytes(content)

    weekly_file = WeeklyFile(
        week_iso=week_iso,
        week_start=validation.week_start,
        week_end=validation.week_end,
        version=version,
        original_filename=safe_name,
        content_hash=content_hash,
        file_size_bytes=len(content),
        storage_path=str(target),
        status=WeeklyFileStatus.VALIDATED,
        uploaded_by=user.id,
    )
    try:
        db.add(weekly_file)
        db.flush()
        line_count, order_count, cash_count = persist_weekly_data(
            db,
            weekly_file,
            validation.orders,
            validation.cash,
        )
        weekly_file.status = WeeklyFileStatus.PROCESSED
        weekly_file.processed_at = datetime.now(UTC)
        db.commit()
        db.refresh(weekly_file)
        return WeeklyFileUploadResult(
            weekly_file=weekly_file,
            line_count=line_count,
            order_count=order_count,
            cash_days=cash_count,
        )
    except Exception:
        db.rollback()
        target.unlink(missing_ok=True)
        raise
