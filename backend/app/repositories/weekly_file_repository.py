from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import WeeklyFile


def get_max_version(db: Session, week_iso: str) -> int:
    value = db.scalar(select(func.max(WeeklyFile.version)).where(WeeklyFile.week_iso == week_iso))
    return int(value or 0)


def get_by_hash(db: Session, content_hash: str) -> WeeklyFile | None:
    return db.scalar(select(WeeklyFile).where(WeeklyFile.content_hash == content_hash))


def get_by_id(db: Session, file_id: UUID) -> WeeklyFile | None:
    return db.get(WeeklyFile, file_id)


def list_files(db: Session, *, limit: int = 50, offset: int = 0) -> list[WeeklyFile]:
    statement = (
        select(WeeklyFile).order_by(WeeklyFile.uploaded_at.desc()).limit(limit).offset(offset)
    )
    return list(db.scalars(statement).all())


def get_by_week(db: Session, week_iso: str) -> list[WeeklyFile]:
    statement = (
        select(WeeklyFile)
        .where(WeeklyFile.week_iso == week_iso)
        .order_by(WeeklyFile.version.desc())
    )
    return list(db.scalars(statement).all())
