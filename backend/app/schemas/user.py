from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.db.models import UserRole


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    username: str
    email: str
    full_name: str
    role: UserRole
    is_active: bool
