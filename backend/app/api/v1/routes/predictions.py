from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.db.models import User
from app.ml.model_service import ModelInputError, ModelLoadError
from app.schemas.prediction import CashPredictionResponse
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

    return CashPredictionResponse(
        week_iso=week_iso,
        target_week_iso=result.target_week_iso,
        target=result.target,
        cash_projection=result.cash_projection,
        model_id=result.model_id,
        model_version=result.model_version,
        generated_at=datetime.now(UTC),
    )
