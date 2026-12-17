from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, require_roles
from app.db.models import User, UserRole
from app.ml.model_service import ModelLoadError
from app.repositories.model_registry_repository import get_active
from app.schemas.prediction import ModelInfoResponse, ModelVersionRead
from app.services.model_registry_service import (
    ModelRegistryError,
    activate_model,
    get_active_model_service,
    get_model_versions,
)

router = APIRouter(prefix="/models")


@router.get("/active", response_model=ModelInfoResponse)
def active_model(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ModelInfoResponse:
    try:
        model = get_active_model_service(db)
    except ModelLoadError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from None
    artifact = model.artifact
    active = get_active(db, artifact.model_id)
    return ModelInfoResponse(
        registry_id=active.id if active else None,
        model_id=artifact.model_id,
        version=artifact.version,
        target=artifact.target,
        features=list(artifact.features),
        alpha=artifact.alpha,
        delta=artifact.delta,
        trained_until=artifact.trained_until,
        validation_total_cost=artifact.validation_total_cost,
    )


@router.get("", response_model=list[ModelVersionRead])
def list_models(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ModelVersionRead]:
    return [
        ModelVersionRead(
            id=item.id,
            model_id=item.model_id,
            version=item.version,
            path=item.path,
            checksum=item.checksum,
            target=item.target,
            alpha=float(item.alpha) if item.alpha is not None else None,
            delta=float(item.delta) if item.delta is not None else None,
            trained_until=(item.trained_until.isoformat() if item.trained_until else None),
            validation_total_cost=(
                float(item.validation_total_cost)
                if item.validation_total_cost is not None
                else None
            ),
            is_active=item.is_active,
            created_at=item.created_at,
        )
        for item in get_model_versions(db)
    ]


@router.post("/{record_id}/activate", response_model=ModelVersionRead)
def activate_model_version(
    record_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> ModelVersionRead:
    try:
        item = activate_model(db, record_id, current_user)
    except ModelRegistryError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from None
    return ModelVersionRead(
        id=item.id,
        model_id=item.model_id,
        version=item.version,
        path=item.path,
        checksum=item.checksum,
        target=item.target,
        alpha=float(item.alpha) if item.alpha is not None else None,
        delta=float(item.delta) if item.delta is not None else None,
        trained_until=item.trained_until.isoformat() if item.trained_until else None,
        validation_total_cost=(
            float(item.validation_total_cost) if item.validation_total_cost is not None else None
        ),
        is_active=item.is_active,
        created_at=item.created_at,
    )
