# -*- coding: utf-8 -*-
"""OE4 (avance): compara las tres políticas sobre las mismas 51 semanas.

Práctica actual      -> compra por orden de llegada hasta agotar la caja.
Esquema convencional -> mochila con la caja pronosticada por ridge MSE.
Sistema propuesto    -> mochila con la caja pronosticada por el criterio de costo.

Todas se costean con la misma caja real y la misma función de costo, de modo que
la única diferencia entre ellas es la regla de decisión.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np
import pandas as pd

from dfl import config, costs, eda, evaluation, io, models, policies
from run_oe2 import construir_instancias


def medir(nombre, selecciones, instancias, y_real):
    filas = []
    for sel, inst, real in zip(selecciones, instancias, y_real):
        d = costs.costo_de_plan(inst["utilidad"], inst["costo"], inst["venta"], sel, real)
        filas.append({"politica": nombre, "sobrecosto": d["sobrecosto"],
                      "costo_financiero": d["costo_financiero"],
                      "penalidad": d["penalidad"],
                      "nivel_atencion": d["nivel_atencion"]})
    det = pd.DataFrame(filas)
    return {
        "politica": nombre,
        "sobrecosto_total": det["sobrecosto"].sum(),
        "costo_financiero": det["costo_financiero"].sum(),
        "penalidad": det["penalidad"].sum(),
        "nivel_atencion": det["nivel_atencion"].mean(),
    }, det


def main():
    panel = io.cargar_plano(config.DATA_PROCESSED / "panel_modelo")
    datos = io.cargar_plano(config.DATA_INTERIM / "datos_depurados")
    instancias = construir_instancias(panel, datos)

    X = panel[config.PREDICTORES].to_numpy(float)
    y = panel[config.TARGET_MODELO].to_numpy(float)
    fechas = pd.to_datetime(panel["fecha_inicio"])
    es_train = (fechas < pd.Timestamp("2026-01-01")).to_numpy()
    idx_tr, idx_test = np.where(es_train)[0], np.where(~es_train)[0]

    esc = models.Escalador().fit(X[es_train])
    Z = esc.transform(X)
    mse = models.RidgeMSE(alpha=100.0).fit(Z[es_train], y[es_train])
    dfl = models.RidgeCosto(c_under=20.0, c_over=1.0, alpha=100.0).fit(
        Z[es_train], y[es_train])

    pred_mse = mse.predict(Z[idx_test])
    pred_dfl = dfl.predict(Z[idx_test])
    inst_test = [instancias[i] for i in idx_test]
    y_test = y[idx_test]

    sel_base = [policies.seleccion_practica_actual(i["costo"], i["caja_real"])
                for i in inst_test]
    sel_conv = [policies.seleccion_optimizada(i["utilidad"], i["costo"], max(p, 0.0))
                for i, p in zip(inst_test, pred_mse)]
    sel_prop = [policies.seleccion_optimizada(i["utilidad"], i["costo"], max(p, 0.0))
                for i, p in zip(inst_test, pred_dfl)]

    resumen = []
    detalles = {}
    for nombre, sel in (("Práctica actual", sel_base),
                        ("Esquema convencional (MSE)", sel_conv),
                        ("Sistema propuesto (DFL)", sel_prop)):
        r, d = medir(nombre, sel, inst_test, y_test)
        resumen.append(r)
        detalles[nombre] = d

    tabla = pd.DataFrame(resumen)
    base = tabla.loc[0, "sobrecosto_total"]
    tabla["reduccion_vs_base_pct"] = (
        100 * (base - tabla["sobrecosto_total"]) / base).round(2)
    eda.guardar_tabla(tabla, "tab_6_23_tres_politicas")

    contraste = evaluation.contraste_pareado(
        detalles["Sistema propuesto (DFL)"]["sobrecosto"].to_numpy(),
        detalles["Práctica actual"]["sobrecosto"].to_numpy(), "Propuesto", "Actual")
    contraste_conv = evaluation.contraste_pareado(
        detalles["Sistema propuesto (DFL)"]["sobrecosto"].to_numpy(),
        detalles["Esquema convencional (MSE)"]["sobrecosto"].to_numpy(),
        "Propuesto", "Convencional")
    tabla_contrastes = pd.concat([contraste, contraste_conv], ignore_index=True)
    eda.guardar_tabla(tabla_contrastes, "tab_6_24_contraste_politicas")

    contraste_atencion = evaluation.contraste_pareado(
        detalles["Sistema propuesto (DFL)"]["nivel_atencion"].to_numpy(),
        detalles["Práctica actual"]["nivel_atencion"].to_numpy(),
        "Atención propuesto", "Atención actual")
    eda.guardar_tabla(contraste_atencion, "tab_6_25_contraste_atencion")

    print("=" * 74)
    print("COMPARACIÓN DE LAS TRES POLÍTICAS — 51 semanas de prueba (2026)")
    print("=" * 74)
    print(tabla.round(3).to_string(index=False))
    print()
    print(tabla_contrastes.to_string(index=False))
    print()
    print(contraste_atencion.to_string(index=False))


if __name__ == "__main__":
    main()
