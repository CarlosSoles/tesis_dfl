from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, require_roles
from app.db.models import User, UserRole
from app.ml.model_service import ModelInputError, ModelLoadError
from app.repositories.purchase_plan_repository import get_by_id, list_items, list_plans
from app.schemas.plan import (
    PlanAdjustmentRequest,
    PlanCreateRequest,
    PlanDecisionRequest,
    PlanItemRead,
    PurchasePlanDetail,
    PurchasePlanRead,
)
from app.services.plan_service import (
    PlanDataError,
    PlanDecisionError,
    PlanNotFoundError,
    adjust_plan,
    create_plan,
    register_decision,
)
from app.services.prediction_service import FeatureNotFoundError

router = APIRouter(prefix="/plans")


def _detail(db: Session, plan) -> PurchasePlanDetail:
    data = PurchasePlanRead.model_validate(plan).model_dump()
    return PurchasePlanDetail(
        **data,
        items=[PlanItemRead.model_validate(item) for item in list_items(db, plan.id)],
    )


@router.post("", response_model=PurchasePlanDetail, status_code=status.HTTP_201_CREATED)
def generate_plan(
    payload: PlanCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.BUYER, UserRole.ADMIN)),
) -> PurchasePlanDetail:
    try:
        plan = create_plan(db, payload.feature_week_iso, current_user)
    except FeatureNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from None
    except PlanDataError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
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
    return _detail(db, plan)


@router.get("", response_model=list[PurchasePlanRead])
def list_purchase_plans(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[PurchasePlanRead]:
    return [
        PurchasePlanRead.model_validate(item) for item in list_plans(db, limit=limit, offset=offset)
    ]


@router.get("/{plan_id}", response_model=PurchasePlanDetail)
def get_purchase_plan(
    plan_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PurchasePlanDetail:
    plan = get_plan(db, plan_id)
    return _detail(db, plan)


@router.patch("/{plan_id}/items", response_model=PurchasePlanDetail)
def adjust_plan_items(
    plan_id: UUID,
    payload: PlanAdjustmentRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.BUYER, UserRole.ADMIN)),
) -> PurchasePlanDetail:
    try:
        plan = adjust_plan(
            db,
            plan_id,
            current_user,
            [(item.item_id, item.action) for item in payload.items],
        )
    except PlanNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from None
    except (PlanDecisionError, PlanDataError) as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from None
    return _detail(db, plan)


@router.post("/{plan_id}/decisions", response_model=PurchasePlanDetail)
def decide_plan(
    plan_id: UUID,
    payload: PlanDecisionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.BUYER, UserRole.ADMIN)),
) -> PurchasePlanDetail:
    try:
        plan = register_decision(
            db,
            plan_id,
            current_user,
            payload.decision,
            payload.comment,
        )
    except PlanNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from None
    except PlanDecisionError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from None
    return _detail(db, plan)


def get_plan(db: Session, plan_id: UUID):
    plan = get_by_id(db, plan_id)
    if plan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan no encontrado.")
    return plan
