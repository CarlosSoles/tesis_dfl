"""Políticas de compra: práctica actual, esquema convencional y sistema propuesto."""
from __future__ import annotations

import numpy as np


def seleccion_practica_actual(costo, caja):
    """Práctica de la empresa: comprar por orden de llegada hasta agotar la caja.

    No prioriza margen ni compara costos: atiende las órdenes en el orden en que
    entraron y se detiene cuando el efectivo no alcanza.
    """
    costo = np.asarray(costo, dtype=float)
    x = np.zeros(costo.size)
    resto = float(caja)
    for j in range(costo.size):
        if costo[j] <= resto:
            x[j] = 1.0
            resto -= costo[j]
    return x


def seleccion_optimizada(utilidad, costo, capacidad):
    """Sistema propuesto: mochila 0-1 que maximiza margen bajo la caja proyectada."""
    from .optimizer import resolver_mochila

    return resolver_mochila(utilidad, costo, capacidad)["x"]
