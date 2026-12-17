# -*- coding: utf-8 -*-
"""Genera las tres tablas compactas del cuerpo (familias, descriptivos, VIF)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd
from dfl import config, eda, io

# ---------- Tabla 7: resumen de variables por familia ----------
familias = pd.DataFrame([
    ("Demanda y resultado",
     "Compra semanal, venta semanal, utilidad semanal, margen %",
     "Volumen comprometido y rentabilidad de la semana",
     "Mide la presión de compra que consume caja"),
    ("Operación",
     "N.° de órdenes de compra, ticket promedio por orden, lead time promedio, lead time p90",
     "Carga operativa y plazo de reposición",
     "Explica cuánto y cuándo hay que desembolsar"),
    ("Financiamiento y canasta",
     "% de órdenes a crédito, días diferidos promedio, rubros activos, HHI, peso del rubro principal, clientes activos, proveedores activos",
     "Estructura del crédito y concentración del surtido",
     "Determina la rigidez de la compra semanal"),
    ("Posición financiera",
     "Caja al inicio, cuentas por cobrar al inicio, cuentas por pagar al inicio",
     "Liquidez disponible al abrir la semana",
     "Predictor directo de la caja de la semana siguiente"),
], columns=["familia", "variables", "que_describe", "uso_en_el_modelo"])
eda.guardar_tabla(familias, "tab_6_07_resumen_familias")

# ---------- Tabla 9: descriptivos compactos ----------
panel = io.cargar_plano(config.DATA_PROCESSED / "panel_semanal")
clave = ["caja_cierre_semana", "caja_inicio_semana", "compra_semana_soles",
         "venta_semana_soles", "margen_pct", "n_oc", "lead_time_prom", "hhi_rubro"]
completo = pd.read_csv(config.OUT_TABLAS / "tab_6_07_descriptivos.csv")
compacto = completo[completo["variable"].isin(clave)][
    ["variable", "etiqueta", "n", "media", "desv_est", "cv", "min", "mediana", "max"]
].copy()
# respeta el orden del relato
compacto["orden"] = compacto["variable"].map({v: i for i, v in enumerate(clave)})
compacto = compacto.sort_values("orden").drop(columns="orden")
eda.guardar_tabla(compacto, "tab_6_09_descriptivos_compacto")
print("compacto:", compacto.shape)

# ---------- Tabla 11: VIF recortado ----------
vif = pd.read_csv(config.OUT_TABLAS / "tab_6_10_vif.csv")
recorte = vif[vif["vif"] >= 10].copy()
eda.guardar_tabla(recorte, "tab_6_11_vif_recortado")
print("vif recortado:", recorte.shape)
print(recorte.to_string(index=False))
