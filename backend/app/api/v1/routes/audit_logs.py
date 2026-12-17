from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_roles
from app.db.models import User, UserRole
from app.repositories.audit_log_repository import list_audit_logs
from app.schemas.audit_log import AuditLogRead

router = APIRouter(prefix="/audit-logs")


@router.get("", response_model=list[AuditLogRead])
def audit_history(
    action: str | None = None,
    entity_type: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.AUDITOR)),
) -> list[AuditLogRead]:
    return [
        AuditLogRead.model_validate(item)
        for item in list_audit_logs(
            db,
            action=action,
            entity_type=entity_type,
            limit=limit,
            offset=offset,
        )
    ]
