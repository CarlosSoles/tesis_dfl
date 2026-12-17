from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

import numpy as np
from sqlalchemy.orm import Session

from app.db.models import (
    AuditLog,
    BuyerDecision,
    DecisionType,
    PlanAction,
    PlanItem,
    PlanStatus,
    PurchasePlan,
    User,
    WeeklyFileStatus,
)
from app.ml.decision_costs import evaluar_acciones, evaluar_plan
from app.ml.optimizer import resolver_mochila
from app.repositories.purchase_plan_repository import get_by_id, list_items
from app.repositories.raw_order_repository import list_by_weekly_file
from app.repositories.weekly_file_repository import get_by_week
from app.services.prediction_service import predict_cash_for_week


class PlanDataError(Exception):
    pass


class PlanNotFoundError(Exception):
    pass


class PlanDecisionError(Exception):
    pass


def create_plan(db: Session, feature_week_iso: str, user: User) -> PurchasePlan:
    prediction = predict_cash_for_week(db, feature_week_iso)
    target_week = prediction.target_week_iso
    files = get_by_week(db, target_week)
    target_file = next(
        (item for item in files if item.status == WeeklyFileStatus.PROCESSED),
        None,
    )
    if target_file is None:
        raise PlanDataError(f"No hay un archivo procesado para la semana objetivo {target_week}.")
    orders = list_by_weekly_file(db, target_file.id)
    if not orders:
        raise PlanDataError(f"No hay órdenes cargadas para la semana objetivo {target_week}.")

    utility = np.array([float(order.margin) for order in orders])
    cost = np.array([float(order.cost) for order in orders])
    sale = np.array([float(order.sale_amount) for order in orders])
    solution = resolver_mochila(utility, cost, prediction.cash_projection)
    decision = evaluar_plan(
        utility,
        cost,
        sale,
        solution["x"],
        prediction.cash_projection,
    )

    plan = PurchasePlan(
        feature_week_iso=feature_week_iso,
        target_week_iso=target_week,
        weekly_file_id=target_file.id,
        cash_projection=prediction.cash_projection,
        sobrecosto_estimado=decision["sobrecosto"],
        margen_no_realizado_estimado=decision["margen_no_realizado"],
        costo_total_estimado=decision["costo_total"],
        nivel_atencion=decision["nivel_atencion"],
        status=PlanStatus.DRAFT,
        model_version=prediction.model_version,
        created_by=user.id,
    )
    db.add(plan)
    db.flush()

    for index, order in enumerate(orders):
        action = decision["actions"][index]
        db.add(
            PlanItem(
                plan_id=plan.id,
                raw_order_id=order.id,
                external_order_id=order.external_order_id,
                action=PlanAction(action),
                cost=order.cost,
                sale_amount=order.sale_amount,
                margin=order.margin,
                selected=action == "comprar",
                reason=_action_reason(action),
            )
        )
    db.add(
        AuditLog(
            user_id=user.id,
            action="plan_created",
            entity_type="purchase_plan",
            entity_id=str(plan.id),
            details={
                "feature_week_iso": feature_week_iso,
                "target_week_iso": target_week,
                "model_version": prediction.model_version,
            },
        )
    )
    db.commit()
    db.refresh(plan)
    return plan


def _action_reason(action: str) -> str:
    if action == "comprar":
        return "Seleccionado para pago con caja disponible."
    if action == "financiar":
        return "No seleccionado; financiar por menor costo que postergar."
    return "No seleccionado; postergar por menor costo que financiar."


def adjust_plan(
    db: Session,
    plan_id,
    user: User,
    changes: list[tuple[UUID, PlanAction]],
) -> PurchasePlan:
    plan = get_by_id(db, plan_id)
    if plan is None:
        raise PlanNotFoundError("Plan no encontrado.")
    if plan.status not in (PlanStatus.DRAFT, PlanStatus.ADJUSTED):
        raise PlanDecisionError("El plan ya tiene una decisión final.")

    items = list_items(db, plan.id)
    items_by_id = {item.id: item for item in items}
    for item in items:
        if item.original_action is None:
            item.original_action = item.action
    for item_id, action in changes:
        if item_id not in items_by_id:
            raise PlanDataError("El ítem no pertenece al plan.")
        items_by_id[item_id].action = action
        items_by_id[item_id].selected = action == PlanAction.COMPRAR
        items_by_id[item_id].reason = _action_reason(action.value)

    if plan.original_costo_total_estimado is None:
        plan.original_sobrecosto_estimado = plan.sobrecosto_estimado
        plan.original_margen_no_realizado_estimado = plan.margen_no_realizado_estimado
        plan.original_costo_total_estimado = plan.costo_total_estimado
        plan.original_nivel_atencion = plan.nivel_atencion
    utility = np.array([float(item.margin) for item in items])
    cost = np.array([float(item.cost) for item in items])
    sale = np.array([float(item.sale_amount) for item in items])
    result = evaluar_acciones(
        utility,
        cost,
        sale,
        [item.action.value for item in items],
        float(plan.cash_projection),
    )
    plan.sobrecosto_estimado = result["sobrecosto"]
    plan.margen_no_realizado_estimado = result["margen_no_realizado"]
    plan.costo_total_estimado = result["costo_total"]
    plan.nivel_atencion = result["nivel_atencion"]
    plan.status = PlanStatus.ADJUSTED
    plan.adjusted_at = datetime.now(UTC)
    plan.updated_at = datetime.now(UTC)
    db.add(
        AuditLog(
            user_id=user.id,
            action="plan_adjusted",
            entity_type="purchase_plan",
            entity_id=str(plan.id),
            details={
                "changes": [
                    {"item_id": str(item_id), "action": action.value} for item_id, action in changes
                ],
                "costo_total": float(plan.costo_total_estimado),
            },
        )
    )
    db.commit()
    db.refresh(plan)
    return plan


def register_decision(
    db: Session,
    plan_id,
    user: User,
    decision: DecisionType,
    comment: str | None,
) -> PurchasePlan:
    plan = get_by_id(db, plan_id)
    if plan is None:
        raise PlanNotFoundError("Plan no encontrado.")
    if plan.status not in (PlanStatus.DRAFT, PlanStatus.ADJUSTED):
        raise PlanDecisionError("El plan ya tiene una decisión registrada.")
    if decision in (DecisionType.ADJUSTED, DecisionType.REJECTED) and not (
        comment and comment.strip()
    ):
        raise PlanDecisionError("Debe registrar un comentario para ajustar o rechazar.")

    plan.status = PlanStatus(decision.value)
    plan.updated_at = datetime.now(UTC)
    db.add(
        BuyerDecision(
            plan_id=plan.id,
            user_id=user.id,
            decision=decision,
            comment=comment,
        )
    )
    db.add(
        AuditLog(
            user_id=user.id,
            action="plan_decision",
            entity_type="purchase_plan",
            entity_id=str(plan.id),
            details={"decision": decision.value, "comment": comment},
        )
    )
    db.commit()
    db.refresh(plan)
    return plan
