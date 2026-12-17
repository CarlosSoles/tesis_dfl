from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.db.models import CashPrediction, User
from app.ml.model_service import ModelInputError, ModelLoadError
from app.repositories.raw_order_repository import list_by_weekly_file
from app.repositories.weekly_feature_repository import get_by_week
from app.repositories.weekly_file_repository import get_by_week as get_files_by_week
from app.schemas.prediction import CashPredictionResponse, PlanningContextResponse
from app.services.model_registry_service import get_active_model_service
from app.services.prediction_service import (
    FeatureNotFoundError,
    predict_cash_for_week,
    target_week_iso,
)

router = APIRouter(prefix="/weeks")


@router.post("/{week_iso}/predict-cash", response_model=CashPredictionResponse)
def predict_cash(
    week_iso: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CashPredictionResponse:
    try:
        target_week_iso(week_iso)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from None

    try:
        result = predict_cash_for_week(db, week_iso)
    except FeatureNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from None
    except ModelLoadError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from None
    except ModelInputError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from None

    db.add(
        CashPrediction(
            feature_week_iso=week_iso,
            target_week_iso=result.target_week_iso,
            target=result.target,
            cash_projection=result.cash_projection,
            model_id=result.model_id,
            model_version=result.model_version,
            created_by=current_user.id,
        )
    )
    db.commit()

    return CashPredictionResponse(
        week_iso=week_iso,
        target_week_iso=result.target_week_iso,
        target=result.target,
        cash_projection=result.cash_projection,
        model_id=result.model_id,
        model_version=result.model_version,
        generated_at=datetime.now(UTC),
    )


@router.get("/{week_iso}/planning-context", response_model=PlanningContextResponse)
def planning_context(
    week_iso: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PlanningContextResponse:
    try:
        target_week = target_week_iso(week_iso)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from None

    features = get_by_week(db, week_iso) is not None
    target_files = [
        item for item in get_files_by_week(db, target_week) if item.status.value == "processed"
    ]
    target_file = target_files[0] if target_files else None
    order_count = len(list_by_weekly_file(db, target_file.id)) if target_file else 0
    model_id = None
    model_version = None
    try:
        model = get_active_model_service(db)
        model_id = model.artifact.model_id
        model_version = model.artifact.version
    except ModelLoadError:
        pass
    return PlanningContextResponse(
        feature_week_iso=week_iso,
        target_week_iso=target_week,
        features_available=features,
        target_file_available=target_file is not None,
        target_order_count=order_count,
        model_id=model_id,
        model_version=model_version,
    )
