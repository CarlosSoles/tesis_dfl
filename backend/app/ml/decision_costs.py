from __future__ import annotations

import numpy as np

from app.ml.decision_params import (
    DELAY_DAYS,
    FACTORING_RATE,
    PENALTY_DAILY_RATE,
)

ACTIONS = ("comprar", "financiar", "postergar")


def evaluar_plan(
    utilidad: np.ndarray,
    costo: np.ndarray,
    venta: np.ndarray,
    seleccion: np.ndarray,
    caja_disponible: float,
) -> dict:
    utility = np.asarray(utilidad, dtype=float)
    cost = np.asarray(costo, dtype=float)
    sale = np.asarray(venta, dtype=float)
    selected = np.asarray(seleccion, dtype=float)

    spend = float(cost @ selected)
    deficit = max(0.0, spend - float(caja_disponible))
    not_selected = selected < 0.5
    finance_cost = cost * FACTORING_RATE
    delay_cost = sale * PENALTY_DAILY_RATE * DELAY_DAYS
    financed = not_selected & (finance_cost <= delay_cost)
    postponed = not_selected & ~financed

    total_financing = deficit * FACTORING_RATE + float(finance_cost[financed].sum())
    total_penalty = float(delay_cost[postponed].sum())
    overcost = total_financing + total_penalty
    margin_lost = float(utility[not_selected].sum())
    total_cost = overcost + margin_lost
    total_sales = float(sale.sum())
    attention = float(sale[~postponed].sum()) / total_sales if total_sales > 0 else None

    actions = []
    for index in range(len(utility)):
        if selected[index] >= 0.5:
            action = "comprar"
        elif financed[index]:
            action = "financiar"
        else:
            action = "postergar"
        actions.append(action)

    return {
        "sobrecosto": overcost,
        "costo_financiero": total_financing,
        "penalidad": total_penalty,
        "margen_no_realizado": margin_lost,
        "costo_total": total_cost,
        "nivel_atencion": attention,
        "deficit": deficit,
        "actions": actions,
        "financed": financed,
        "postponed": postponed,
    }


def evaluar_acciones(
    utilidad: np.ndarray,
    costo: np.ndarray,
    venta: np.ndarray,
    acciones: list[str],
    caja_disponible: float,
) -> dict:
    utility = np.asarray(utilidad, dtype=float)
    cost = np.asarray(costo, dtype=float)
    sale = np.asarray(venta, dtype=float)
    action_array = np.asarray(acciones)
    selected = action_array == "comprar"
    financed = action_array == "financiar"
    postponed = action_array == "postergar"
    spend = float(cost[selected].sum())
    deficit = max(0.0, spend - float(caja_disponible))
    financing = deficit * FACTORING_RATE + float((cost[financed] * FACTORING_RATE).sum())
    penalty = float((sale[postponed] * PENALTY_DAILY_RATE * DELAY_DAYS).sum())
    overcost = financing + penalty
    margin_lost = float(utility[~selected].sum())
    total_sales = float(sale.sum())
    attention = float(sale[~postponed].sum()) / total_sales if total_sales > 0 else None
    return {
        "sobrecosto": overcost,
        "costo_financiero": financing,
        "penalidad": penalty,
        "margen_no_realizado": margin_lost,
        "costo_total": overcost + margin_lost,
        "nivel_atencion": attention,
        "deficit": deficit,
    }
