from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.db.models import User
from app.repositories.cash_prediction_repository import list_predictions
from app.schemas.prediction_history import CashPredictionRead

router = APIRouter(prefix="/predictions")


@router.get("", response_model=list[CashPredictionRead])
def prediction_history(
    week_iso: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[CashPredictionRead]:
    return [
        CashPredictionRead.model_validate(item)
        for item in list_predictions(
            db,
            week_iso=week_iso,
            limit=limit,
            offset=offset,
        )
    ]
