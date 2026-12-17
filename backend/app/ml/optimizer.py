from __future__ import annotations

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp


def resolver_mochila(
    utilidad: np.ndarray,
    costo: np.ndarray,
    capacidad: float,
    tolerancia: float = 1e-9,
) -> dict:
    utility = np.asarray(utilidad, dtype=float)
    cost = np.asarray(costo, dtype=float)
    n = utility.size
    if n == 0:
        return {
            "x": np.array([]),
            "valor": 0.0,
            "gasto": 0.0,
            "holgura": max(float(capacidad), 0.0),
        }
    capacity = max(float(capacidad), 0.0)
    if cost.sum() <= capacity + tolerancia:
        return {
            "x": np.ones(n),
            "valor": float(utility.sum()),
            "gasto": float(cost.sum()),
            "holgura": capacity - float(cost.sum()),
        }
    result = milp(
        c=-utility,
        constraints=LinearConstraint(cost.reshape(1, -1), -np.inf, capacity),
        integrality=np.ones(n),
        bounds=Bounds(0, 1),
    )
    if not result.success:
        return {
            "x": np.zeros(n),
            "valor": 0.0,
            "gasto": 0.0,
            "holgura": capacity,
        }
    selected = np.round(result.x).astype(int)
    return {
        "x": selected,
        "valor": float(utility @ selected),
        "gasto": float(cost @ selected),
        "holgura": capacity - float(cost @ selected),
    }
