from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_current_user
from app.db.models import User
from app.ml.model_service import ModelLoadError, get_model_service
from app.schemas.prediction import ModelInfoResponse

router = APIRouter(prefix="/models")


@router.get("/active", response_model=ModelInfoResponse)
def active_model(current_user: User = Depends(get_current_user)) -> ModelInfoResponse:
    try:
        model = get_model_service()
    except ModelLoadError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from None
    artifact = model.artifact
    return ModelInfoResponse(
        model_id=artifact.model_id,
        version=artifact.version,
        target=artifact.target,
        features=list(artifact.features),
        alpha=artifact.alpha,
        delta=artifact.delta,
        trained_until=artifact.trained_until,
        validation_total_cost=artifact.validation_total_cost,
    )
