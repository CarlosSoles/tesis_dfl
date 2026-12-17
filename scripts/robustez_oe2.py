# -*- coding: utf-8 -*-
"""Robustez del OE2: peso del costo, alpha por criterio y validación con ventanas móviles.

Corrige tres debilidades declaradas del experimento:
  1. El peso 20:1 estaba fijado a mano.
  2. Alpha era común a los tres criterios.
  3. La evaluación usaba una sola partición temporal.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import numpy as np
import pandas as pd

from dfl import config, costs, eda, evaluation, io, models, policies
from run_oe2 import construir_instancias

COMPOSITE = True  # el costo que se optimiza incluye el margen no realizado


def costo(predicciones, instancias):
    total = 0.0
    for pred, inst in zip(predicciones, instancias):
        sel = policies.seleccion_optimizada(inst["utilidad"], inst["costo"], max(pred, 0.0))
        d = costs.costo_de_plan(inst["utilidad"], inst["costo"], inst["venta"], sel,
                                inst["caja_real"])
        total += d["sobrecosto"] + float(inst["utilidad"][sel < 0.5].sum())
    return total


def ajustar(Z_tr, y_tr, inst_tr, criterio, *, alpha, peso=None, q=None):
    if criterio == "mse":
        return models.RidgeMSE(alpha=alpha).fit(Z_tr, y_tr)
    if criterio == "costo":
        return models.RidgeCosto(c_under=peso, c_over=1.0, alpha=alpha).fit(Z_tr, y_tr)
    return models.RidgeCuantil(quantile=q, alpha=alpha).fit(Z_tr, y_tr)


def main():
    panel = io.cargar_plano(config.DATA_PROCESSED / "panel_modelo")
    datos = io.cargar_plano(config.DATA_INTERIM / "datos_depurados")
    inst = construir_instancias(panel, datos)
    X = panel[config.PREDICTORES].to_numpy(float)
    y = panel[config.TARGET_MODELO].to_numpy(float)
    fechas = pd.to_datetime(panel["fecha_inicio"])

    # ---------------------------------------------------------------- 1 y 2
    tr = (fechas < pd.Timestamp("2026-01-01")).to_numpy()
    idx_tr = np.where(tr)[0]
    corte = int(len(idx_tr) * 0.8)
    esc = models.Escalador().fit(X[idx_tr])
    Z = esc.transform(X)
    Z_in, y_in = Z[idx_tr[:corte]], y[idx_tr[:corte]]
    Z_val, y_val = Z[idx_tr[corte:]], y[idx_tr[corte:]]
    inst_val = [inst[i] for i in idx_tr[corte:]]

    # peso del costo
    filas = []
    for peso in (1, 2, 5, 10, 20, 50, 100):
        m = models.RidgeCosto(c_under=peso, c_over=1.0, alpha=100.0).fit(Z_in, y_in)
        filas.append({"peso_subestimar": peso,
                      "costo_validacion": costo(m.predict(Z_val), inst_val)})
    tabla_peso = pd.DataFrame(filas)
    mejor_peso = float(tabla_peso.loc[tabla_peso["costo_validacion"].idxmin(), "peso_subestimar"])
    eda.guardar_tabla(tabla_peso, "tab_6_30_peso_costo")

    # alpha por criterio
    filas = []
    for criterio in ("mse", "costo", "cuantil"):
        for alpha in (1, 10, 100, 1000):
            extra = {"peso": mejor_peso} if criterio == "costo" else ({"q": 0.6} if criterio == "cuantil" else {})
            m = ajustar(Z_in, y_in, inst_val, criterio, alpha=alpha, **extra)
            filas.append({"criterio": criterio, "alpha": alpha,
                          "costo_validacion": costo(m.predict(Z_val), inst_val)})
    tabla_alpha = pd.DataFrame(filas)
    tabla_alpha["elegido"] = tabla_alpha.groupby("criterio")["costo_validacion"].transform("min") == tabla_alpha["costo_validacion"]
    eda.guardar_tabla(tabla_alpha, "tab_6_31_alpha_criterios")
    alphas = {c: float(g.loc[g["costo_validacion"].idxmin(), "alpha"])
              for c, g in tabla_alpha.groupby("criterio")}

    # cuantil
    filas = []
    for q in (0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8):
        m = models.RidgeCuantil(quantile=q, alpha=alphas["cuantil"]).fit(Z_in, y_in)
        filas.append({"cuantil": q, "costo_validacion": costo(m.predict(Z_val), inst_val)})
    tabla_q = pd.DataFrame(filas)
    mejor_q = float(tabla_q.loc[tabla_q["costo_validacion"].idxmin(), "cuantil"])
    eda.guardar_tabla(tabla_q, "tab_6_32_calibracion_cuantil_v2")

    print(f"peso elegido: {mejor_peso} | alpha por criterio: {alphas} | cuantil: {mejor_q}")

    # ---------------------------------------------------------------- 3
    ventanas = [("2025 (H1+H2)", pd.Timestamp("2025-01-01")),
                ("2025 (H2)", pd.Timestamp("2025-07-01")),
                ("2026", pd.Timestamp("2026-01-01"))]
    filas = []
    for nombre, corte_test in ventanas:
        tr = (fechas < corte_test).to_numpy()
        te = (fechas >= corte_test) & (fechas < corte_test + pd.DateOffset(months=12)) if nombre != "2026" else (fechas >= corte_test)
        if te.sum() < 5:
            continue
        esc = models.Escalador().fit(X[tr])
        Z = esc.transform(X)
        mod = {
            "MSE": ajustar(Z[tr], y[tr], None, "mse", alpha=alphas["mse"]),
            "Costo": ajustar(Z[tr], y[tr], None, "costo", alpha=alphas["costo"], peso=mejor_peso),
            "Cuantil": ajustar(Z[tr], y[tr], None, "cuantil", alpha=alphas["cuantil"], q=mejor_q),
        }
        inst_te = [inst[i] for i in np.where(te)[0]]
        costos = {k: costo(m.predict(Z[te]), inst_te) for k, m in mod.items()}
        preds = {k: m.predict(Z[te]) for k, m in mod.items()}
        # costo semanal para el contraste
        semanal = {}
        for k, pr in preds.items():
            v = []
            for p, i2 in zip(pr, inst_te):
                sel = policies.seleccion_optimizada(i2["utilidad"], i2["costo"], max(p, 0.0))
                d = costs.costo_de_plan(i2["utilidad"], i2["costo"], i2["venta"], sel, i2["caja_real"])
                v.append(d["sobrecosto"] + float(i2["utilidad"][sel < 0.5].sum()))
            semanal[k] = np.array(v)
        c_cos = evaluation.contraste_pareado(semanal["Costo"], semanal["MSE"], "Costo", "MSE")
        c_cua = evaluation.contraste_pareado(semanal["Cuantil"], semanal["MSE"], "Cuantil", "MSE")
        filas.append({
            "ventana": nombre, "semanas_prueba": int(te.sum()),
            "MSE": costos["MSE"], "Costo": costos["Costo"], "Cuantil": costos["Cuantil"],
            "dif_costo_pct": 100 * (costos["Costo"] - costos["MSE"]) / costos["MSE"],
            "dif_cuantil_pct": 100 * (costos["Cuantil"] - costos["MSE"]) / costos["MSE"],
            "p_costo": float(c_cos.iloc[0]["p_valor_t"]),
            "p_cuantil": float(c_cua.iloc[0]["p_valor_t"]),
        })
    tabla_ventanas = pd.DataFrame(filas)
    eda.guardar_tabla(tabla_ventanas, "tab_6_33_ventanas_moviles")

    print()
    print(tabla_peso.round(0).to_string(index=False))
    print()
    print(tabla_alpha.round(0).to_string(index=False))
    print()
    print(tabla_ventanas.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
