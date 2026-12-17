from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy.orm import Session

from app.repositories.weekly_feature_repository import get_by_week
from app.services.model_registry_service import get_active_model_service
from app.services.weekly_file_validation import parse_week_iso


class FeatureNotFoundError(Exception):
    pass


@dataclass
class PredictionResult:
    feature_week_iso: str
    target_week_iso: str
    target: str
    cash_projection: float
    model_id: str
    model_version: int


def target_week_iso(week_iso: str, weeks: int = 2) -> str:
    start, _ = parse_week_iso(week_iso)
    target = start + timedelta(weeks=weeks)
    iso = target.isocalendar()
    return f"{iso.year}-S{iso.week:02d}"


def predict_cash_for_week(db: Session, week_iso: str) -> PredictionResult:
    feature = get_by_week(db, week_iso)
    if feature is None:
        raise FeatureNotFoundError("No hay variables semanales para esa semana.")
    model = get_active_model_service(db)
    projection = model.predict(feature.features)
    return PredictionResult(
        feature_week_iso=week_iso,
        target_week_iso=target_week_iso(week_iso),
        target=model.artifact.target,
        cash_projection=projection,
        model_id=model.artifact.model_id,
        model_version=model.artifact.version,
    )
