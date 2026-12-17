from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.security import verify_password
from app.db.models import User
from app.repositories.user_repository import get_user_by_identifier


def authenticate_user(
    db: Session,
    username: str,
    password: str,
) -> User | None:
    user = get_user_by_identifier(db, username)
    if user is None or not user.is_active:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user
