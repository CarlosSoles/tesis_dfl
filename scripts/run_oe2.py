# -*- coding: utf-8 -*-
"""OE2: comparación MSE vs DFL-calibración.

El esquema convencional es una regresión ridge entrenada con error cuadrático.
El esquema DFL-calibración parte de la predicción MSE y aprende un sesgo aditivo
escalar en validación temporal, minimizando el costo total de la decisión
(sobrecosto de financiamiento y atraso más margen no realizado).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from dfl import config, costs, eda, evaluation, features, io, models, optimizer


def construir_instancias(panel, datos):
    """Órdenes de compra de la semana objetivo, alineadas con el panel."""
    d = features.agregar_llave_semanal(datos, config.COL_FECHA_OC)
    d["costo"] = d["TOTAL COMPRA"].fillna(0)
    d["venta"] = d["TOTAL VENTA + IGV"].fillna(0)
    d["utilidad"] = d["UTILIDAD"].fillna(0)
    ocs = (d.groupby(["semana_id", "OC"], observed=True)
             .agg(costo=("costo", "sum"), venta=("venta", "sum"),
                  utilidad=("utilidad", "sum")).reset_index())
    por_semana = {k: v for k, v in ocs.groupby("semana_id")}
    salida = []
    for fila in panel.itertuples():
        o = por_semana.get(fila.semana_objetivo)
        if o is None or len(o) == 0:
            salida.append({"utilidad": np.array([]), "costo": np.array([]),
                           "venta": np.array([]),
                           "caja_real": float(getattr(fila, config.TARGET_MODELO))})
            continue
        salida.append({"utilidad": o["utilidad"].to_numpy(float),
                       "costo": o["costo"].to_numpy(float),
                       "venta": o["venta"].to_numpy(float),
                       "caja_real": float(getattr(fila, config.TARGET_MODELO))})
    return salida


def evaluar_predicciones(predicciones, instancias, y_true, *, penalidad_diaria=None,
                         factor_capacidad=1.0):
    """Costo semanal de un plan generado con cada predicción."""
    filas = []
    for pred, inst, real in zip(predicciones, instancias, y_true):
        cap = max(float(pred) * float(factor_capacidad), 0.0)
        plan = optimizer.resolver_mochila(inst["utilidad"], inst["costo"], cap)
        det = costs.costo_de_plan(inst["utilidad"], inst["costo"], inst["venta"],
                                  plan["x"], float(real), penalidad_diaria=penalidad_diaria)
        perdido = float(inst["utilidad"][plan["x"] < 0.5].sum())
        perfecto = optimizer.resolver_mochila(inst["utilidad"], inst["costo"],
                                              max(float(real), 0.0))
        det_perf = costs.costo_de_plan(inst["utilidad"], inst["costo"], inst["venta"],
                                       perfecto["x"], float(real),
                                       penalidad_diaria=penalidad_diaria)
        perdido_perf = float(inst["utilidad"][perfecto["x"] < 0.5].sum())
        costo_total = det["sobrecosto"] + perdido
        costo_total_perf = det_perf["sobrecosto"] + perdido_perf
        filas.append({
            "sobrecosto": det["sobrecosto"],
            "costo_financiero": det["costo_financiero"],
            "penalidad": det["penalidad"],
            "margen_perdido": perdido,
            "costo_total": costo_total,
            "nivel_atencion": det["nivel_atencion"],
            "regret": det["sobrecosto"] - det_perf["sobrecosto"],
            "deficit_plan": det["deficit"],
        })
    return pd.DataFrame(filas)


def evaluar_modelo(nombre, predicciones, y_true, instancias, **kwargs):
    met = evaluation.metricas_prediccion(y_true, predicciones)
    det = evaluar_predicciones(predicciones, instancias, y_true, **kwargs)
    resumen = {
        "modelo": nombre,
        "RMSE (S/)": met["rmse"],
        "MAE (S/)": met["mae"],
        "R²": met["r2"],
        "Sesgo (S/)": met["sesgo"],
        "Sobrecosto (S/)": det["sobrecosto"].sum(),
        "Margen no realizado (S/)": det["margen_perdido"].sum(),
        "Costo total (S/)": det["costo_total"].sum(),
        "Regret medio (S/)": det["regret"].mean(),
        "Atención": det["nivel_atencion"].mean(),
        "Semanas con déficit": int((det["deficit_plan"] > 0).sum()),
    }
    return resumen, det


def main():
    print("=" * 74)
    print("OE2 — MSE vs DFL-calibración")
    print("=" * 74)

    panel = io.cargar_plano(config.DATA_PROCESSED / "panel_modelo")
    datos = io.cargar_plano(config.DATA_INTERIM / "datos_depurados")
    instancias = construir_instancias(panel, datos)

    X = panel[config.PREDICTORES].to_numpy(float)
    y = panel[config.TARGET_MODELO].to_numpy(float)
    fechas = pd.to_datetime(panel["fecha_objetivo"])
    es_train = (fechas < pd.Timestamp("2026-01-01")).to_numpy()
    idx_tr = np.where(es_train)[0]
    idx_test = np.where(~es_train)[0]
    print(f"semanas: {len(panel)} | entrenamiento: {len(idx_tr)} | prueba: {len(idx_test)}")

    esc = models.Escalador().fit(X[idx_tr])
    Z = esc.transform(X)

    # ---------------- validación interna y selección de alpha ----------------
    corte = int(len(idx_tr) * 0.8)
    idx_inner, idx_val = idx_tr[:corte], idx_tr[corte:]
    filas = []
    for a in (0.1, 1.0, 10.0, 100.0):
        m = models.RidgeMSE(alpha=a).fit(Z[idx_inner], y[idx_inner])
        pred = m.predict(Z[idx_val])
        filas.append({"Alpha": a,
                      "RMSE de validación (S/)": float(np.sqrt(np.mean((y[idx_val] - pred) ** 2)))})
    grilla = pd.DataFrame(filas).sort_values("RMSE de validación (S/)")
    eda.guardar_tabla(grilla, "tab_6_15_grilla_alpha")
    alpha = float(grilla.iloc[0]["Alpha"])
    print(f"alpha seleccionado: {alpha}")

    # ---------------- calibración decisional del sesgo ----------------
    m_inner = models.RidgeMSE(alpha=alpha).fit(Z[idx_inner], y[idx_inner])
    mse_val = m_inner.predict(Z[idx_val])
    media_val = float(np.mean(mse_val))
    inst_val = [instancias[i] for i in idx_val]
    y_val = y[idx_val]

    cal_rows = []
    for rel in np.round(np.arange(-1.0, 1.51, 0.05), 2):
        shift = float(rel) * media_val
        det = evaluar_predicciones(mse_val + shift, inst_val, y_val)
        cal_rows.append({
            "Desplazamiento relativo": float(rel),
            "Sesgo δ (S/)": shift,
            "Sobrecosto en validación (S/)": det["sobrecosto"].sum(),
            "Costo total en validación (S/)": det["costo_total"].sum(),
            "Atención en validación": det["nivel_atencion"].mean(),
        })
    calib = pd.DataFrame(cal_rows)
    eda.guardar_tabla(calib, "tab_6_17_calibracion_dfl")
    mejor = calib.loc[calib["Costo total en validación (S/)"].idxmin()]
    delta = float(mejor["Sesgo δ (S/)"])
    rel_opt = float(mejor["Desplazamiento relativo"])
    print(f"sesgo δ: {delta:,.2f} | relativo: {rel_opt:.2f} | costo total validación: "
          f"{mejor['Costo total en validación (S/)']:,.2f}")

    # ---------------- modelo final y prueba ----------------
    m_final = models.RidgeMSE(alpha=alpha).fit(Z[idx_tr], y[idx_tr])
    pred_mse = m_final.predict(Z[idx_test])
    pred_dfl = pred_mse + delta
    y_test = y[idx_test]
    inst_test = [instancias[i] for i in idx_test]

    res_mse, det_mse = evaluar_modelo("MSE", pred_mse, y_test, inst_test)
    res_dfl, det_dfl = evaluar_modelo("DFL-calibración", pred_dfl, y_test, inst_test)

    pred_tabla = pd.DataFrame([res_mse, res_dfl])[
        ["modelo", "RMSE (S/)", "MAE (S/)", "R²", "Sesgo (S/)"]]
    eda.guardar_tabla(pred_tabla, "tab_6_18_metricas_prediccion")

    dec_tabla = pd.DataFrame([res_mse, res_dfl])[
        ["modelo", "Sobrecosto (S/)", "Margen no realizado (S/)", "Costo total (S/)",
         "Regret medio (S/)", "Atención", "Semanas con déficit"]]
    eda.guardar_tabla(dec_tabla, "tab_6_19_metricas_decision")

    # ---------------- contraste pareado ----------------
    contraste = pd.concat([
        evaluation.contraste_pareado(
            det_dfl["costo_total"].to_numpy(),
            det_mse["costo_total"].to_numpy(), "DFL-calibración", "MSE").assign(
                metrica="Costo total"),
        evaluation.contraste_pareado(
            det_dfl["sobrecosto"].to_numpy(), det_mse["sobrecosto"].to_numpy(),
            "DFL-calibración", "MSE").assign(metrica="Sobrecosto"),
        evaluation.contraste_pareado(
            det_dfl["nivel_atencion"].to_numpy(), det_mse["nivel_atencion"].to_numpy(),
            "DFL-calibración", "MSE").assign(metrica="Nivel de atención"),
    ], ignore_index=True)
    eda.guardar_tabla(contraste, "tab_6_20_contraste")

    # ---------------- sensibilidad ----------------
    filas = []
    for escenario, pen in config.PARAMS_NEGOCIO["escenarios_penalidad"].items():
        for nombre, pred in (("MSE", pred_mse), ("DFL-calibración", pred_dfl)):
            det = evaluar_predicciones(pred, inst_test, y_test, penalidad_diaria=pen)
            filas.append({"Escenario": escenario, "Penalidad diaria (%)": pen * 100,
                          "Modelo": nombre, "Costo total (S/)": det["costo_total"].sum()})
    sens = pd.DataFrame(filas)
    sens_pivot = sens.pivot_table(index=["Escenario", "Penalidad diaria (%)"],
                                  columns="Modelo", values="Costo total (S/)").reset_index()
    sens_pivot = sens_pivot[["Escenario", "Penalidad diaria (%)", "MSE", "DFL-calibración"]]
    sens_pivot["Reducción (%)"] = (100 * (sens_pivot["MSE"] - sens_pivot["DFL-calibración"])
                                   / sens_pivot["MSE"]).round(2)
    eda.guardar_tabla(sens_pivot, "tab_6_21_sensibilidad")

    cash_rows = []
    for f in (0.4, 0.6, 0.8, 0.9, 1.0, 1.1, 1.2, 1.4, 1.6, 2.0):
        row = {"Caja proyectada (proporción de la real)": f}
        for nombre, pred in (("MSE", pred_mse), ("DFL-calibración", pred_dfl)):
            det = evaluar_predicciones(pred, inst_test, y_test, factor_capacidad=f)
            row[f"{nombre} (S/)"] = det["costo_total"].sum()
        row["Reducción (%)"] = (100 * (row["MSE (S/)"] - row["DFL-calibración (S/)"])
                                 / row["MSE (S/)"]) if row["MSE (S/)"] else np.nan
        cash_rows.append(row)
    cash = pd.DataFrame(cash_rows)
    eda.guardar_tabla(cash, "tab_6_22_sensibilidad_caja")

    # ---------------- parámetros seleccionados ----------------
    parametros = pd.DataFrame([
        ("alpha", alpha),
        ("sesgo relativo óptimo", rel_opt),
        ("sesgo δ (S/)", delta),
        ("Costo total de validación en el óptimo (S/)", mejor["Costo total en validación (S/)"]),
    ], columns=["Parámetro", "Valor"])
    eda.guardar_tabla(parametros, "tab_6_16_parametros")

    # ---------------- figuras ----------------
    eda.aplicar_estilo()
    fig, ax = plt.subplots(figsize=(6.8, 4.2))
    ax.plot(calib["Desplazamiento relativo"], calib["Costo total en validación (S/)"],
            marker="o", color=config.PALETA["principal"], linewidth=1.5)
    ax.axvline(rel_opt, linestyle="--", color=config.PALETA["acento"])
    ax.set_xlabel("Desplazamiento relativo del pronóstico MSE")
    ax.set_ylabel("Costo total en validación (S/)")
    ax.set_title("Calibración del sesgo por costo total de la decisión")
    eda.guardar_figura(fig, "fig_oe2_04_calibracion_dfl")

    fig, ax = plt.subplots(figsize=(6.8, 5))
    ax.scatter(y_test, pred_mse, s=22, alpha=0.65, label="MSE", color=config.PALETA["neutro"])
    ax.scatter(y_test, pred_dfl, s=22, alpha=0.65, label="DFL-calibración",
               color=config.PALETA["acento"])
    lim = [0, max(y_test.max(), pred_mse.max(), pred_dfl.max()) * 1.05]
    ax.plot(lim, lim, "--", color="black", linewidth=1)
    ax.set_xlabel("Caja real al inicio de la semana t+2 (S/)")
    ax.set_ylabel("Caja pronosticada (S/)")
    ax.set_title("Caja real frente a caja pronosticada en las 52 semanas de prueba")
    ax.legend()
    eda.guardar_figura(fig, "fig_oe2_01_predicho_vs_real")

    fig, ax = plt.subplots(figsize=(6.8, 4.2))
    ax.plot(np.arange(1, len(det_mse) + 1), det_mse["costo_total"],
            label="MSE", color=config.PALETA["neutro"], linewidth=1.2)
    ax.plot(np.arange(1, len(det_dfl) + 1), det_dfl["costo_total"],
            label="DFL-calibración", color=config.PALETA["acento"], linewidth=1.2)
    ax.set_xlabel("Semana de prueba")
    ax.set_ylabel("Costo total semanal (S/)")
    ax.set_title("Costo total semanal por criterio de entrenamiento")
    ax.legend()
    eda.guardar_figura(fig, "fig_oe2_02_costo_total_semanal")

    fig, ax = plt.subplots(figsize=(6.8, 4.2))
    ax.plot(cash["Caja proyectada (proporción de la real)"], cash["MSE (S/)"],
            marker="o", label="MSE", color=config.PALETA["neutro"])
    ax.plot(cash["Caja proyectada (proporción de la real)"], cash["DFL-calibración (S/)"],
            marker="o", label="DFL-calibración", color=config.PALETA["acento"])
    ax.axvline(1.0, linestyle="--", color="black", linewidth=1)
    ax.set_xlabel("Caja proyectada como proporción de la caja real")
    ax.set_ylabel("Costo total acumulado (S/)")
    ax.set_title("Sensibilidad del costo total al nivel de caja proyectada")
    ax.legend()
    eda.guardar_figura(fig, "fig_oe2_03_sensibilidad_caja")

    print("\n--- predicción ---")
    print(pred_tabla.round(3).to_string(index=False))
    print("\n--- decisión ---")
    print(dec_tabla.round(2).to_string(index=False))
    print("\n--- contraste ---")
    print(contraste.to_string(index=False))
    print("\n--- sensibilidad ---")
    print(sens_pivot.round(2).to_string(index=False))
    print("\nfin")


if __name__ == "__main__":
    main()
