from __future__ import annotations

from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.db.models import User


def get_user_by_identifier(db: Session, identifier: str) -> User | None:
    statement = select(User).where(or_(User.username == identifier, User.email == identifier))
    return db.scalar(statement)


def get_user_by_id(db: Session, user_id: UUID) -> User | None:
    return db.get(User, user_id)
