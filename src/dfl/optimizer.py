"""Modelo de asignación semanal: mochila 0-1 con restricción de caja.

Dos modos:
    exacto      -> programa entero mixto (scipy.milp), solución binaria
    relajado    -> relajación lineal (scipy.linprog), solución fraccionaria y
                   precio sombra de la restricción de caja

El precio sombra es la pieza que permite entrenar el predictor orientado a la
decisión cuando la caja actúa como límite y no como coeficiente del objetivo:
indica cuánto mejora el margen por cada sol adicional de caja disponible.
"""
from __future__ import annotations

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linprog, milp


def resolver_mochila(utilidad, costo, capacidad, *, relajado=False, tolerancia=1e-9):
    """Resuelve max suma(utilidad*x) sujeto a suma(costo*x) <= capacidad, 0 <= x <= 1.

    Devuelve un diccionario con:
        x          vector de decisión
        valor      margen total del plan
        gasto      caja consumida por las órdenes seleccionadas
        sombra     precio sombra de la capacidad (solo en modo relajado)
        holgura    caja no utilizada
    """
    utilidad = np.asarray(utilidad, dtype=float)
    costo = np.asarray(costo, dtype=float)
    n = utilidad.size
    if n == 0:
        return {"x": np.array([]), "valor": 0.0, "gasto": 0.0, "sombra": 0.0, "holgura": capacidad}

    capacidad = max(float(capacidad), 0.0)
    if costo.sum() <= capacidad + tolerancia:
        x = np.ones(n)
        return {"x": x, "valor": float(utilidad.sum()), "gasto": float(costo.sum()),
                "sombra": 0.0, "holgura": capacidad - float(costo.sum())}

    if relajado:
        res = linprog(c=-utilidad, A_ub=costo.reshape(1, -1), b_ub=[capacidad],
                      bounds=[(0, 1)] * n, method="highs")
        x = res.x if res.success else np.zeros(n)
        sombra = 0.0
        if res.success and getattr(res, "ineqlin", None) is not None:
            # el marginal viene con signo negativo (minimización)
            sombra = float(-np.atleast_1d(res.ineqlin.marginals)[0])
        valor = float(utilidad @ x)
        gasto = float(costo @ x)
        return {"x": x, "valor": valor, "gasto": gasto, "sombra": sombra,
                "holgura": capacidad - gasto}

    # programa entero
    res = milp(c=-utilidad,
               constraints=LinearConstraint(costo.reshape(1, -1), -np.inf, capacidad),
               integrality=np.ones(n),
               bounds=Bounds(0, 1))
    if not res.success:
        return {"x": np.zeros(n), "valor": 0.0, "gasto": 0.0, "sombra": 0.0, "holgura": capacidad}
    x = np.round(res.x).astype(int)
    gasto = float(costo @ x)
    return {"x": x, "valor": float(utilidad @ x), "gasto": gasto, "sombra": 0.0,
            "holgura": capacidad - gasto}


def valor_optimo(utilidad, costo, capacidad):
    """Valor óptimo del problema; se usa para calcular el regret."""
    return resolver_mochila(utilidad, costo, capacidad)["valor"]


def precio_sombra(utilidad, costo, capacidad, delta=None):
    """Precio sombra por diferencias finitas sobre el valor óptimo entero."""
    costo = np.asarray(costo, dtype=float)
    paso = delta if delta is not None else max(1.0, 0.01 * float(np.sum(costo)))
    v0 = valor_optimo(utilidad, costo, capacidad)
    v1 = valor_optimo(utilidad, costo, capacidad + paso)
    return (v1 - v0) / paso
def plan_relajado_rapido(utilidad, costo, capacidad):
    """Mochila fraccionaria por ratio utilidad/costo, con precio sombra implícito.

    Es la relajación lineal del problema: se llena la capacidad en orden
    decreciente de ratio y el precio sombra es el ratio del artículo de corte.
    Se usa dentro del entrenamiento porque resuelve en microsegundos.
    """
    utilidad = np.asarray(utilidad, dtype=float)
    costo = np.asarray(costo, dtype=float)
    n = utilidad.size
    x = np.zeros(n)
    if n == 0 or capacidad <= 0:
        return {"x": x, "valor": 0.0, "gasto": 0.0, "sombra": 0.0}
    ratio = np.divide(utilidad, costo, out=np.full(n, np.inf), where=costo > 0)
    orden = np.argsort(-ratio)
    resto = float(capacidad)
    sombra = 0.0
    for j in orden:
        if resto <= 1e-9:
            break
        if costo[j] <= resto:
            x[j] = 1.0
            resto -= costo[j]
        else:
            x[j] = resto / costo[j]
            sombra = float(ratio[j])
            resto = 0.0
    return {"x": x, "valor": float(utilidad @ x), "gasto": float(costo @ x), "sombra": sombra}
