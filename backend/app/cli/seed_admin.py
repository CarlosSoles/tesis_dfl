from __future__ import annotations

import os

from sqlalchemy import or_, select

from app.core.security import hash_password
from app.db.models import User, UserRole
from app.db.session import get_session


def seed_admin() -> None:
    username = os.getenv("ADMIN_USERNAME", "admin")
    password = os.getenv("ADMIN_PASSWORD")
    email = os.getenv("ADMIN_EMAIL", "admin@cimenta.local")
    full_name = os.getenv("ADMIN_FULL_NAME", "Administrador")

    if not password:
        raise SystemExit("ADMIN_PASSWORD es obligatorio para crear el administrador.")

    with get_session() as session:
        existing = session.scalar(
            select(User).where(or_(User.username == username, User.email == email))
        )
        if existing is not None:
            print(f"El usuario administrador ya existe: {existing.username}")
            return

        user = User(
            username=username,
            email=email,
            full_name=full_name,
            hashed_password=hash_password(password),
            role=UserRole.ADMIN,
            is_active=True,
        )
        session.add(user)
        session.commit()
        print(f"Usuario administrador creado: {user.username}")


if __name__ == "__main__":
    seed_admin()
