# -*- coding: utf-8 -*-
"""Calcula las tres políticas y guarda tablas y figuras (requiere scipy y matplotlib)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(r"C:\Users\Carlos Ahumada Soles\OneDrive\Documentos\tesis\salvemos la tesis\ejecucicon_tesis")
sys.path.insert(0, str(ROOT / "tesis_dfl" / "src"))
sys.path.insert(0, str(ROOT / "tesis_dfl" / "scripts"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from dfl import config, costs, eda, evaluation, io, models, policies
from run_oe2 import construir_instancias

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
semanas = list(panel["semana_id"].iloc[idx])

sel_base = [policies.seleccion_practica_actual(i["costo"], i["caja_real"]) for i in test]
sel_conv = [policies.seleccion_optimizada(i["utilidad"], i["costo"], max(p, 0.0))
            for i, p in zip(test, mse.predict(Z[idx]))]
sel_prop = [policies.seleccion_optimizada(i["utilidad"], i["costo"], max(p, 0.0))
            for i, p in zip(test, dfl.predict(Z[idx]))]


def medir(nombre, selecciones):
    filas = []
    for sel, i in zip(selecciones, test):
        d = costs.costo_de_plan(i["utilidad"], i["costo"], i["venta"], sel, i["caja_real"])
        perdido = float(i["utilidad"][sel < 0.5].sum())
        filas.append({"politica": nombre, "sobrecosto": d["sobrecosto"],
                      "costo_financiero": d["costo_financiero"],
                      "penalidad": d["penalidad"], "margen_perdido": perdido,
                      "costo_total": d["sobrecosto"] + perdido,
                      "nivel_atencion": d["nivel_atencion"]})
    return pd.DataFrame(filas)


detalles = {
    "Práctica actual": medir("Práctica actual", sel_base),
    "Convencional (MSE)": medir("Convencional (MSE)", sel_conv),
    "Sistema propuesto (DFL)": medir("Sistema propuesto (DFL)", sel_prop),
}
resumen = pd.DataFrame([{
    "politica": k,
    "sobrecosto": d["sobrecosto"].sum(),
    "margen_perdido": d["margen_perdido"].sum(),
    "costo_total": d["costo_total"].sum(),
    "nivel_atencion": d["nivel_atencion"].mean(),
} for k, d in detalles.items()])
base = resumen.loc[0, "costo_total"]
resumen["reduccion_pct"] = (100 * (base - resumen["costo_total"]) / base).round(2)
eda.guardar_tabla(resumen, "tab_6_26_tres_politicas")

cont_base = evaluation.contraste_pareado(
    detalles["Sistema propuesto (DFL)"]["costo_total"].to_numpy(),
    detalles["Práctica actual"]["costo_total"].to_numpy(), "Propuesto", "Actual")
cont_conv = evaluation.contraste_pareado(
    detalles["Sistema propuesto (DFL)"]["costo_total"].to_numpy(),
    detalles["Convencional (MSE)"]["costo_total"].to_numpy(), "Propuesto", "Convencional")
contrastes = pd.concat([cont_base, cont_conv], ignore_index=True)
eda.guardar_tabla(contrastes, "tab_6_27_contraste_total")

cont_at = evaluation.contraste_pareado(
    detalles["Sistema propuesto (DFL)"]["nivel_atencion"].to_numpy(),
    detalles["Práctica actual"]["nivel_atencion"].to_numpy(), "Propuesto", "Actual")
eda.guardar_tabla(cont_at, "tab_6_28_contraste_atencion")

detalle_semanal = pd.concat([d.assign(semana=semanas) for d in detalles.values()],
                            ignore_index=True)
eda.guardar_tabla(detalle_semanal, "tab_6_29_detalle_politicas")

# figuras
eda.aplicar_estilo()
fig, ax = plt.subplots(figsize=(7, 4.4))
etiquetas = ["Práctica\nactual", "Convencional\n(MSE)", "Propuesto\n(DFL)"]
x = np.arange(3)
sobre = resumen["sobrecosto"].to_numpy()
margen = resumen["margen_perdido"].to_numpy()
ax.bar(x, sobre, color=config.PALETA["secundario"], label="Sobrecosto de financiamiento y atraso")
ax.bar(x, margen, bottom=sobre, color=config.PALETA["alerta"], label="Margen no realizado")
for i, total in enumerate(sobre + margen):
    ax.text(i, total, f"S/ {total/1e6:.2f} M", ha="center", va="bottom", fontsize=9)
ax.set_xticks(x, etiquetas)
ax.set_ylabel("Costo total de la decisión (S/)")
ax.set_title("Costo total por política en las 51 semanas de prueba")
ax.legend(fontsize=8)
eda.guardar_figura(fig, "fig_oe4_01_costo_total_politicas")

fig, ax = plt.subplots(figsize=(9, 4.2))
for k, color in (("Práctica actual", config.PALETA["neutro"]),
                 ("Convencional (MSE)", config.PALETA["secundario"]),
                 ("Sistema propuesto (DFL)", config.PALETA["acento"])):
    ax.plot(np.cumsum(detalles[k]["costo_total"].to_numpy()), label=k, color=color, linewidth=1.6)
ax.set_xlabel("Semana de prueba")
ax.set_ylabel("Costo total acumulado (S/)")
ax.set_title("Costo acumulado de la decisión, 2026")
ax.legend(fontsize=8)
eda.guardar_figura(fig, "fig_oe4_02_costo_acumulado")

print(resumen.round(1).to_string(index=False))
print()
print(contrastes.to_string(index=False))
print()
print(cont_at.to_string(index=False))
