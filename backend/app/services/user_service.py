from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.models import AuditLog, User, UserRole
from app.repositories.user_repository import (
    get_by_email,
    get_by_username,
    get_user_by_id,
    list_users,
)
from app.schemas.user import UserCreate, UserUpdate


class UserConflictError(Exception):
    pass


class UserNotFoundError(Exception):
    pass


class UserOperationError(Exception):
    pass


def get_users(db: Session) -> list[User]:
    return list_users(db)


def create_user(db: Session, payload: UserCreate, actor: User) -> User:
    if get_by_username(db, payload.username) is not None:
        raise UserConflictError("El nombre de usuario ya existe.")
    if get_by_email(db, payload.email) is not None:
        raise UserConflictError("El correo ya está registrado.")
    user = User(
        username=payload.username,
        email=payload.email,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        role=payload.role,
        is_active=payload.is_active,
    )
    db.add(user)
    db.flush()
    db.add(
        AuditLog(
            user_id=actor.id,
            action="user_created",
            entity_type="user",
            entity_id=str(user.id),
            details={"username": user.username, "role": user.role.value},
        )
    )
    db.commit()
    db.refresh(user)
    return user


def update_user(
    db: Session,
    user_id: UUID,
    payload: UserUpdate,
    actor: User,
) -> User:
    user = get_user_by_id(db, user_id)
    if user is None:
        raise UserNotFoundError("Usuario no encontrado.")
    if payload.email and payload.email != user.email:
        if get_by_email(db, payload.email) is not None:
            raise UserConflictError("El correo ya está registrado.")
        user.email = payload.email
    if payload.full_name:
        user.full_name = payload.full_name
    if payload.is_active is not None:
        if user.id == actor.id and not payload.is_active:
            raise UserOperationError("No puedes desactivar tu propio usuario.")
        user.is_active = payload.is_active
    if payload.role is not None:
        if user.id == actor.id and payload.role != UserRole.ADMIN:
            raise UserOperationError("No puedes quitarte el rol administrador.")
        user.role = payload.role
    db.add(
        AuditLog(
            user_id=actor.id,
            action="user_updated",
            entity_type="user",
            entity_id=str(user.id),
            details=payload.model_dump(mode="json", exclude_none=True),
        )
    )
    db.commit()
    db.refresh(user)
    return user


def reset_password(
    db: Session,
    user_id: UUID,
    password: str,
    actor: User,
) -> User:
    user = get_user_by_id(db, user_id)
    if user is None:
        raise UserNotFoundError("Usuario no encontrado.")
    user.hashed_password = hash_password(password)
    db.add(
        AuditLog(
            user_id=actor.id,
            action="user_password_reset",
            entity_type="user",
            entity_id=str(user.id),
            details={"username": user.username},
        )
    )
    db.commit()
    db.refresh(user)
    return user
