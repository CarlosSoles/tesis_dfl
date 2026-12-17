from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import ModelRegistry


def list_models(db: Session) -> list[ModelRegistry]:
    statement = select(ModelRegistry).order_by(ModelRegistry.model_id, ModelRegistry.version.desc())
    return list(db.scalars(statement).all())


def get_active(db: Session, model_id: str | None = None) -> ModelRegistry | None:
    statement = select(ModelRegistry).where(ModelRegistry.is_active.is_(True))
    if model_id:
        statement = statement.where(ModelRegistry.model_id == model_id)
    statement = statement.order_by(ModelRegistry.created_at.desc())
    return db.scalar(statement)


def get_by_id(db: Session, model_id: UUID) -> ModelRegistry | None:
    return db.get(ModelRegistry, model_id)


def get_by_model_version(db: Session, model_id: str, version: int) -> ModelRegistry | None:
    return db.scalar(
        select(ModelRegistry).where(
            ModelRegistry.model_id == model_id,
            ModelRegistry.version == version,
        )
    )
