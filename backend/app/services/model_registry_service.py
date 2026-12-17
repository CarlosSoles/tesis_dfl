from __future__ import annotations

from datetime import date
from pathlib import Path
from uuid import UUID

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.db.models import AuditLog, ModelRegistry, User
from app.ml.model_service import (
    ModelService,
    get_model_service,
    get_model_service_for_path,
)
from app.repositories.model_registry_repository import (
    get_active,
    get_by_id,
    get_by_model_version,
    list_models,
)


class ModelRegistryError(Exception):
    pass


def register_model(
    db: Session,
    path: str | Path,
    *,
    activate: bool = False,
) -> ModelRegistry:
    artifact_path = Path(path)
    service = ModelService.from_path(artifact_path)
    artifact = service.artifact
    record = get_by_model_version(db, artifact.model_id, artifact.version)
    if record is None:
        record = ModelRegistry(
            model_id=artifact.model_id,
            version=artifact.version,
            path=str(artifact_path),
            checksum=artifact.checksum,
            target=artifact.target,
            alpha=artifact.alpha,
            delta=artifact.delta,
            trained_until=(
                date.fromisoformat(artifact.trained_until) if artifact.trained_until else None
            ),
            validation_total_cost=artifact.validation_total_cost,
            metrics={
                "validation_total_cost": artifact.validation_total_cost,
                "alpha": artifact.alpha,
                "delta": artifact.delta,
            },
            is_active=False,
        )
        db.add(record)
        db.flush()
    else:
        record.path = str(artifact_path)
        record.checksum = artifact.checksum
        record.target = artifact.target
        record.alpha = artifact.alpha
        record.delta = artifact.delta
        record.validation_total_cost = artifact.validation_total_cost
        record.trained_until = (
            date.fromisoformat(artifact.trained_until) if artifact.trained_until else None
        )
        record.metrics = {
            "validation_total_cost": artifact.validation_total_cost,
            "alpha": artifact.alpha,
            "delta": artifact.delta,
        }

    active = get_active(db, artifact.model_id)
    if activate or active is None:
        db.execute(
            update(ModelRegistry)
            .where(ModelRegistry.model_id == artifact.model_id)
            .values(is_active=False)
        )
        record.is_active = True
    db.commit()
    db.refresh(record)
    return record


def activate_model(
    db: Session,
    record_id: UUID,
    actor: User | None = None,
) -> ModelRegistry:
    record = get_by_id(db, record_id)
    if record is None:
        raise ModelRegistryError("Versión de modelo no encontrada.")
    db.execute(
        update(ModelRegistry)
        .where(ModelRegistry.model_id == record.model_id)
        .values(is_active=False)
    )
    record.is_active = True
    if actor is not None:
        db.add(
            AuditLog(
                user_id=actor.id,
                action="model_activated",
                entity_type="model_registry",
                entity_id=str(record.id),
                details={
                    "model_id": record.model_id,
                    "version": record.version,
                },
            )
        )
    db.commit()
    db.refresh(record)
    return record


def get_model_versions(db: Session) -> list[ModelRegistry]:
    return list_models(db)


def get_active_model_service(db: Session) -> ModelService:
    active = get_active(db)
    if active is None:
        return get_model_service()
    return get_model_service_for_path(active.path)
