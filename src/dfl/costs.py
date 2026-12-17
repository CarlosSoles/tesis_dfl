"""Costo de una decisión de compra: financiamiento, atraso y nivel de atención.

Es la función que convierte un plan de compras en soles de sobrecosto. Sin ella
no hay forma de comparar dos predictores: ambos producen un plan, pero lo que
se compara es lo que ese plan cuesta.
"""
from __future__ import annotations

import numpy as np

from . import config


def tasa_factoring(dias=None, mensual=None):
    """Costo del factoring para el período: 1,8 % mensual llevado a 45 días."""
    dias = dias or config.PARAMS_NEGOCIO["dias_financiamiento"]
    mensual = mensual or config.PARAMS_NEGOCIO["costo_financiero_mensual"]
    return mensual * dias / 30.0


def costo_de_plan(utilidad, costo, venta, seleccion, caja_disponible,
                  dias_atraso=7.0, penalidad_diaria=None, tasa=None):
    """Costo total del plan y sus componentes.

    Args:
        utilidad, costo, venta: vectores por orden de compra de la semana.
        seleccion: vector 0/1 con las órdenes pagadas con caja propia.
        caja_disponible: caja real con la que se ejecuta el plan.
        dias_atraso: días que se posterga una orden no atendida.
        penalidad_diaria: 0,25 % diario por defecto.
        tasa: costo del factoring para el período (2,7 % por defecto).

    Returns:
        dict con costo_financiero, penalidad, sobrecosto, nivel_atencion y detalle.
    """
    utilidad = np.asarray(utilidad, dtype=float)
    costo = np.asarray(costo, dtype=float)
    venta = np.asarray(venta, dtype=float)
    seleccion = np.asarray(seleccion, dtype=float)

    tasa = tasa if tasa is not None else tasa_factoring()
    penalidad_diaria = (penalidad_diaria if penalidad_diaria is not None
                        else config.PARAMS_NEGOCIO["penalidad_diaria"])

    gasto = float(costo @ seleccion)
    deficit = max(0.0, gasto - float(caja_disponible))

    # las órdenes no seleccionadas se financian o se postergan según cuál cuesta menos
    no_sel = seleccion < 0.5
    costo_fin_no_sel = costo * tasa
    costo_atraso_no_sel = venta * penalidad_diaria * dias_atraso
    financiar = no_sel & (costo_fin_no_sel <= costo_atraso_no_sel)
    postergar = no_sel & ~financiar

    costo_financiero = deficit * tasa + float(costo_fin_no_sel[financiar].sum())
    penalidad = float(costo_atraso_no_sel[postergar].sum())

    valor_total = float(venta.sum())
    atendido = float(venta[~postergar].sum())
    nivel_atencion = atendido / valor_total if valor_total > 0 else np.nan

    return {
        "costo_financiero": costo_financiero,
        "penalidad": penalidad,
        "sobrecosto": costo_financiero + penalidad,
        "nivel_atencion": nivel_atencion,
        "ordenes_postergadas": int(postergar.sum()),
        "ordenes_financiadas": int(financiar.sum()),
        "gasto_caja_propia": gasto,
        "deficit": deficit,
        "margen_plan": float(utilidad @ seleccion),
    }


def sobrecosto_de_capacidad(utilidad, costo, venta, capacidad, caja_real, **kw):
    """Atajo: resuelve la mochila con `capacidad` y costea el plan con `caja_real`."""
    from .optimizer import resolver_mochila

    plan = resolver_mochila(utilidad, costo, capacidad)
    detalle = costo_de_plan(utilidad, costo, venta, plan["x"], caja_real, **kw)
    detalle["margen_plan"] = plan["valor"]
    return detalle
