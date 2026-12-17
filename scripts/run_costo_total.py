# -*- coding: utf-8 -*-
"""Compara las tres políticas agregando el margen no realizado (margen en riesgo)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import numpy as np
import pandas as pd

from dfl import config, costs, io, models, policies
from run_oe2 import construir_instancias


def medir(nombre, selecciones, instancias, y_real):
    filas = []
    for sel, inst, real in zip(selecciones, instancias, y_real):
        d = costs.costo_de_plan(inst["utilidad"], inst["costo"], inst["venta"], sel, real)
        postergadas = inst["utilidad"][sel < 0.5]
        margen_perdido = float(postergadas[postergadas > 0].sum())
        filas.append({
            "politica": nombre,
            "sobrecosto": d["sobrecosto"],
            "margen_perdido": margen_perdido,
            "costo_total": d["sobrecosto"] + margen_perdido,
            "nivel_atencion": d["nivel_atencion"],
            "margen_capturado": float(inst["utilidad"][sel >= 0.5].sum()),
        })
    return pd.DataFrame(filas)


def main():
    panel = io.cargar_plano(config.DATA_PROCESSED / "panel_modelo")
    datos = io.cargar_plano(config.DATA_INTERIM / "datos_depurados")
    inst = construir_instancias(panel, datos)

    X = panel[config.PREDICTORES].to_numpy(float)
    y = panel[config.TARGET_MODELO].to_numpy(float)
    fechas = pd.to_datetime(panel["fecha_inicio"])
    tr = (fechas < pd.Timestamp("2026-01-01")).to_numpy()

    esc = models.Escalador().fit(X[tr])
    Z = esc.transform(X)
    mse = models.RidgeMSE(alpha=100.0).fit(Z[tr], y[tr])
    dfl = models.RidgeCosto(c_under=20.0, c_over=1.0, alpha=100.0).fit(Z[tr], y[tr])

    idx = np.where(~tr)[0]
    test = [inst[i] for i in idx]
    pred_mse, pred_dfl = mse.predict(Z[idx]), dfl.predict(Z[idx])

    sel_base = [policies.seleccion_practica_actual(i["costo"], i["caja_real"]) for i in test]
    sel_conv = [policies.seleccion_optimizada(i["utilidad"], i["costo"], max(p, 0.0))
                for i, p in zip(test, pred_mse)]
    sel_prop = [policies.seleccion_optimizada(i["utilidad"], i["costo"], max(p, 0.0))
                for i, p in zip(test, pred_dfl)]

    marcos = [("Práctica actual", sel_base),
              ("Esquema convencional (MSE)", sel_conv),
              ("Sistema propuesto (DFL)", sel_prop)]
    tabla = pd.concat([medir(n, s, test, y[idx]) for n, s in marcos], ignore_index=True)
    resumen = tabla.groupby("politica", sort=False).agg(
        sobrecosto=("sobrecosto", "sum"),
        margen_perdido=("margen_perdido", "sum"),
        costo_total=("costo_total", "sum"),
        margen_capturado=("margen_capturado", "sum"),
        nivel_atencion=("nivel_atencion", "mean")).reset_index()

    base = resumen.loc[0, "costo_total"]
    resumen["reduccion_total_pct"] = (100 * (base - resumen["costo_total"]) / base).round(2)
    base_sobre = resumen.loc[0, "sobrecosto"]
    resumen["reduccion_sobrecosto_pct"] = (
        100 * (base_sobre - resumen["sobrecosto"]) / base_sobre).round(2)
    print("=" * 78)
    print("COSTO TOTAL DE LA DECISIÓN = sobrecosto + margen no realizado")
    print("=" * 78)
    print(resumen.round(1).to_string(index=False))
    print()
    for p in resumen["politica"]:
        sub = tabla[tabla["politica"] == p]
        print(f"{p}: sobrecosto S/ {sub['sobrecosto'].sum():,.0f} | "
              f"margen perdido S/ {sub['margen_perdido'].sum():,.0f} | "
              f"total S/ {sub['costo_total'].sum():,.0f}")

    # contraste pareado del costo total: propuesto vs actual
    from dfl import evaluation, eda
    a = tabla[tabla["politica"] == "Sistema propuesto (DFL)"]["costo_total"].to_numpy()
    b = tabla[tabla["politica"] == "Práctica actual"]["costo_total"].to_numpy()
    c = tabla[tabla["politica"] == "Esquema convencional (MSE)"]["costo_total"].to_numpy()
    cont = pd.concat([
        evaluation.contraste_pareado(a, b, "Propuesto", "Actual"),
        evaluation.contraste_pareado(a, c, "Propuesto", "Convencional")], ignore_index=True)
    print()
    print(cont.to_string(index=False))
    eda.guardar_tabla(resumen, "tab_6_26_costo_total_politicas")
    eda.guardar_tabla(cont, "tab_6_27_contraste_costo_total")


if __name__ == "__main__":
    main()
