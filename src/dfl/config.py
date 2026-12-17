"""Configuración central del sistema DFL — Grupo Cimenta.

Aquí viven las rutas, los parámetros del negocio y las listas cerradas de
variables. Ningún notebook debe redefinir estos valores: los importa de aquí
para que exista una sola fuente de verdad (trazabilidad, objetivo específico 1).
"""
from __future__ import annotations

from pathlib import Path

# --------------------------------------------------------------------------
# Rutas del proyecto
# --------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[2]

DATA_RAW = ROOT / "data" / "raw"
DATA_INTERIM = ROOT / "data" / "interim"
DATA_PROCESSED = ROOT / "data" / "processed"
OUT_FIGURAS = ROOT / "outputs" / "figuras"
OUT_TABLAS = ROOT / "outputs" / "tablas"
OUT_LOGS = ROOT / "outputs" / "logs"

for _p in (DATA_INTERIM, DATA_PROCESSED, OUT_FIGURAS, OUT_TABLAS, OUT_LOGS):
    _p.mkdir(parents=True, exist_ok=True)

RAW_FILE = DATA_RAW / "DATASET_GRUPO_CIMENTA_2024_2026.xlsx"

# --------------------------------------------------------------------------
# Hojas del libro y fila de encabezado (0-based) de cada una
# --------------------------------------------------------------------------
HOJA_DATOS = "DATA GENERAL"
HOJA_CAJA = "CAJA DIARIA"
HOJA_PARAMS = "PARAMETROS"
HEADER_DATOS = 3      # fila 4 del Excel
HEADER_CAJA = 3       # fila 4 del Excel

# --------------------------------------------------------------------------
# Parámetros del negocio (fuente: hoja PARAMETROS del dataset)
# --------------------------------------------------------------------------
PARAMS_NEGOCIO = {
    "costo_financiero_mensual": 0.018,   # 1,8 % mensual por factoring
    "dias_financiamiento": 45,           # plazo del factoring
    "penalidad_diaria": 0.0025,          # 0,25 % de la venta por día de atraso
    "tasa_tension": 0.25,                # 25 % de semanas con compra > caja
    "cv_caja": 0.96,                     # CV observado de la caja
    "escenarios_penalidad": {            # análisis de sensibilidad (0,7 / 1,75 / 3,5 % semanal)
        "bajo": 0.0010,
        "medio": 0.0025,
        "alto": 0.0050,
    },
}

# --------------------------------------------------------------------------
# Variable objetivo y etiqueta de clase
# --------------------------------------------------------------------------
# Objetivo continuo (OE2): caja al cierre de la semana.
# Equivale a la caja de inicio de la semana siguiente, que es la "disponibilidad
# de caja" que el optimizador usará como restricción presupuestaria.
TARGET = "caja_cierre_semana"
TARGET_ALIAS = "caja_inicio_siguiente"

# Etiqueta operativa para el EDA y el balance de clases (OE1):
# tasa de cobertura = caja de inicio / compra de la semana.
UMBRAL_DEFICIT = 1.00    # < 1,0  -> la caja no alcanza para la compra comprometida
UMBRAL_HOLGURA = 1.25    # > 1,25 -> holgura; entre ambos, semana ajustada

# Horizonte de predicción: se pronostica la caja al inicio de la semana t+2.
# Los 18 predictores se conocen al cierre de la semana t; el objetivo es la caja
# al inicio de la semana t+2, que es el presupuesto del plan de compras de esa
# semana. Así ningún predictor es posterior al momento de predecir.
HORIZONTE = 2
TARGET_MODELO = "caja_objetivo_h2"
ETIQUETA = "clase_semana"
ETIQUETA_BINARIA = "deficit"

# --------------------------------------------------------------------------
# Los 18 predictores (lista cerrada, OE1 -> OE2)
# --------------------------------------------------------------------------
PREDICTORES = [
    "compra_semana_soles",        # 1  demanda comprometida de la semana
    "venta_semana_soles",         # 2  facturación de la semana
    "utilidad_semana_soles",      # 3  margen bruto generado
    "margen_pct",                 # 4  rentabilidad relativa
    "n_oc",                       # 5  carga operativa (órdenes)
    "ticket_promedio_oc",         # 6  tamaño medio de la orden
    "lead_time_prom",             # 7  plazo medio de reposición
    "lead_time_p90",              # 8  cola de plazos (riesgo de atraso)
    "pct_oc_credito",             # 9  proporción de compras a crédito
    "dias_diferidos_prom",        # 10 días de diferimiento promedio
    "n_rubros_activos",           # 11 diversidad de la canasta
    "hhi_rubro",                  # 12 concentración de compras por rubro
    "pct_compra_rubro_top",       # 13 peso del rubro dominante
    "n_clientes_activos",         # 14 base de clientes de la semana
    "n_proveedores_activos",      # 15 base de proveedores de la semana
    "caja_inicio_semana",         # 16 caja disponible al abrir la semana
    "cxc_inicio_semana",          # 17 cuentas por cobrar al abrir la semana
    "cxp_inicio_semana",          # 18 cuentas por pagar al abrir la semana
]

# Variables de identificación y de auditoría (no son predictores)
COLUMNAS_ID = ["semana_id", "anio", "semana_num", "fecha_inicio", "fecha_fin"]

# --------------------------------------------------------------------------
# Columnas numéricas del dataset crudo que se usan en la agregación
# --------------------------------------------------------------------------
COL_ANIO = "AÑO"
COL_SEMANA = "SEMANA"
COL_FECHA_OC = "FECHA O/C"
COL_FECHA_ENTREGA = "FECHA ENTREGA"

# --------------------------------------------------------------------------
# Estilo de figuras (consistente para el capítulo 6)
# --------------------------------------------------------------------------
PALETA = {
    "principal": "#1F3864",
    "acento": "#C00000",
    "neutro": "#7F7F7F",
    "secundario": "#2E75B6",
    "alerta": "#ED7D31",
    "ok": "#548235",
}
COLORES_CLASE = {
    "déficit": PALETA["acento"],
    "ajustada": PALETA["alerta"],
    "holgada": PALETA["ok"],
}
DPI = 300
FIG_SIZE = (8.0, 4.5)

# Etiquetas legibles en español para tablas y figuras del capítulo
ETIQUETAS_VARS = {
    "compra_semana_soles": "Compra semanal (S/)",
    "venta_semana_soles": "Venta semanal (S/)",
    "utilidad_semana_soles": "Utilidad semanal (S/)",
    "margen_pct": "Margen (%)",
    "n_oc": "N.° de órdenes de compra",
    "ticket_promedio_oc": "Ticket promedio por OC (S/)",
    "lead_time_prom": "Lead time promedio (días)",
    "lead_time_p90": "Lead time p90 (días)",
    "pct_oc_credito": "Órdenes a crédito (%)",
    "dias_diferidos_prom": "Días diferidos promedio",
    "n_rubros_activos": "Rubros activos",
    "hhi_rubro": "Índice HHI de rubros",
    "pct_compra_rubro_top": "Peso del rubro principal (%)",
    "n_clientes_activos": "Clientes activos",
    "n_proveedores_activos": "Proveedores activos",
    "caja_inicio_semana": "Caja al inicio (S/)",
    "cxc_inicio_semana": "Cuentas por cobrar al inicio (S/)",
    "cxp_inicio_semana": "Cuentas por pagar al inicio (S/)",
    "caja_cierre_semana": "Caja al cierre (S/)",
    "caja_objetivo_h2": "Caja al inicio de la semana t+2 (S/)",
    "tasa_cobertura": "Tasa de cobertura de caja",
}
