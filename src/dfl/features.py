"""Construcción del panel semanal y del panel semana x rubro.

Unidad de análisis del estudio: la semana operativa (lunes a domingo, ISO).
El panel maestro tiene una fila por semana (n = 157) y es el insumo del OE2.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config


# --------------------------------------------------------------------------
# Llave semanal
# --------------------------------------------------------------------------
def _asegurar_fecha(df: pd.DataFrame, col: str) -> pd.DataFrame:
    """Garantiza que la columna sea datetime (un CSV la devuelve como texto)."""
    if col in df.columns and not pd.api.types.is_datetime64_any_dtype(df[col]):
        df = df.copy()
        df[col] = pd.to_datetime(df[col], errors="coerce")
    return df


def agregar_llave_semanal(df: pd.DataFrame, col_fecha: str) -> pd.DataFrame:
    """Añade semana_id, año, número de semana ISO y fechas de inicio y fin."""
    df = _asegurar_fecha(df, col_fecha)
    iso = df[col_fecha].dt.isocalendar()
    df["anio"] = iso["year"].astype("Int64")
    df["semana_num"] = iso["week"].astype("Int64")
    df["semana_id"] = (df["anio"].astype("string") + "-S" +
                       df["semana_num"].astype("string").str.zfill(2))
    df["fecha_inicio"] = df[col_fecha] - pd.to_timedelta(
        df[col_fecha].dt.weekday, unit="D")
    df["fecha_fin"] = df["fecha_inicio"] + pd.Timedelta(days=6)
    return df


# --------------------------------------------------------------------------
# Panel semanal maestro
# --------------------------------------------------------------------------
def construir_panel_semanal(datos: pd.DataFrame, caja: pd.DataFrame) -> pd.DataFrame:
    """Agrega las líneas de compra a nivel semanal y le pega la caja de la semana."""
    d = agregar_llave_semanal(datos, config.COL_FECHA_OC)

    # --- agregación de las líneas de compra-venta ---
    d["costo_linea"] = d["TOTAL COMPRA"].fillna(0)
    d["venta_linea"] = d["TOTAL VENTA + IGV"].fillna(0)
    d["utilidad_linea"] = d["UTILIDAD"].fillna(0)
    d["lead_time_limpio"] = d["LEAD TIME"].clip(lower=0)

    g = d.groupby("semana_id", observed=True)
    panel = pd.DataFrame({
        "anio": g["anio"].first(),
        "semana_num": g["semana_num"].first(),
        "fecha_inicio": g["fecha_inicio"].first(),
        "fecha_fin": g["fecha_fin"].first(),
        "compra_semana_soles": g["costo_linea"].sum(),
        "venta_semana_soles": g["venta_linea"].sum(),
        "utilidad_semana_soles": g["utilidad_linea"].sum(),
        "n_oc": g["OC"].nunique(),
        "n_lineas": g.size(),
        "lead_time_prom": g["lead_time_limpio"].mean(),
        "lead_time_p90": g["lead_time_limpio"].quantile(0.90),
        "dias_diferidos_prom": g["DIAS_DIFERIDOS"].mean(),
        "n_rubros_activos": g["RUBRO"].nunique(),
        "n_clientes_activos": g["CLIENTE"].nunique(),
        "n_proveedores_activos": g["PROVEEDOR"].nunique(),
        "costo_financiero_semana": g["COSTO_FINANCIERO"].sum(),
        "penalidad_atraso_semana": g["PENALIDAD_ATRASO"].sum(),
        "margen_en_riesgo_semana": g["MARGEN_EN_RIESGO"].sum(),
    }).reset_index()

    # --- indicadores derivados ---
    panel["margen_pct"] = np.where(
        panel["venta_semana_soles"] > 0,
        100 * panel["utilidad_semana_soles"] / panel["venta_semana_soles"],
        np.nan)
    panel["ticket_promedio_oc"] = panel["compra_semana_soles"] / panel["n_oc"]

    # concentración por rubro (HHI sobre la compra de la semana)
    compra_rubro = (d.groupby(["semana_id", "RUBRO"], observed=True)["costo_linea"]
                      .sum().reset_index())
    total = compra_rubro.groupby("semana_id")["costo_linea"].transform("sum")
    compra_rubro["share"] = np.where(total > 0, compra_rubro["costo_linea"] / total, 0.0)
    hhi = (compra_rubro.assign(hhi=compra_rubro["share"] ** 2)
           .groupby("semana_id")["hhi"].sum())
    top = compra_rubro.groupby("semana_id")["share"].max()
    panel["hhi_rubro"] = panel["semana_id"].map(hhi)
    panel["pct_compra_rubro_top"] = 100 * panel["semana_id"].map(top)

    # proporción de órdenes a crédito (a nivel de OC, no de línea)
    ocs = (d.groupby(["semana_id", "OC"], observed=True)["TIPO DE COMPRA"]
             .first().reset_index())
    ocs["es_credito"] = ocs["TIPO DE COMPRA"].eq("CREDITO")
    pct_credito = ocs.groupby("semana_id")["es_credito"].mean() * 100
    panel["pct_oc_credito"] = panel["semana_id"].map(pct_credito)

    # estado de decisión dominante de la semana (uso en OE3/OE4, no es predictor)
    estado = (d.groupby("semana_id")["ESTADO_DECISION"]
                .agg(lambda s: s.mode().iloc[0] if not s.mode().empty else np.nan))
    panel["estado_decision_dominante"] = panel["semana_id"].map(estado)

    # --- caja semanal desde la hoja diaria ---
    c = caja.copy()
    c = agregar_llave_semanal(c, "fecha")
    cg = c.sort_values("fecha").groupby("semana_id", observed=True)
    caja_sem = pd.DataFrame({
        "caja_inicio_semana": cg["caja"].first(),
        "caja_cierre_semana": cg["caja"].last(),
        "cxc_inicio_semana": cg["cxc"].first(),
        "cxp_inicio_semana": cg["cxp"].first(),
        "dias_con_caja": cg.size(),
    }).reset_index()

    panel = panel.merge(caja_sem, on="semana_id", how="left")
    panel = panel.sort_values(["anio", "semana_num"]).reset_index(drop=True)

    # --- objetivo y etiqueta ---
    panel[config.TARGET] = panel["caja_cierre_semana"]
    panel[config.TARGET_ALIAS] = panel["caja_inicio_semana"].shift(-1)
    panel = etiquetar(panel)

    # orden de columnas: ids, predictores, objetivo, etiqueta, derivadas de costo
    orden = (config.COLUMNAS_ID + config.PREDICTORES +
             [config.TARGET, config.TARGET_ALIAS, "tasa_cobertura",
              config.ETIQUETA, config.ETIQUETA_BINARIA,
              "estado_decision_dominante", "n_lineas", "dias_con_caja",
              "costo_financiero_semana", "penalidad_atraso_semana",
              "margen_en_riesgo_semana"])
    panel = panel[[c for c in orden if c in panel.columns]]
    return panel


def etiquetar(panel: pd.DataFrame) -> pd.DataFrame:
    """Calcula tasa de cobertura y las dos etiquetas operativas."""
    p = panel.copy()
    p["tasa_cobertura"] = np.where(
        p["compra_semana_soles"] > 0,
        p["caja_inicio_semana"] / p["compra_semana_soles"],
        np.nan)
    p[config.ETIQUETA_BINARIA] = (p["tasa_cobertura"] < config.UMBRAL_DEFICIT).astype("Int64")
    condiciones = [
        p["tasa_cobertura"] < config.UMBRAL_DEFICIT,
        p["tasa_cobertura"] < config.UMBRAL_HOLGURA,
    ]
    p[config.ETIQUETA] = np.select(condiciones, ["déficit", "ajustada"],
                                   default="holgada")
    p.loc[p["tasa_cobertura"].isna(), config.ETIQUETA] = "sin dato"
    return p


# --------------------------------------------------------------------------
# Dataset de modelado (puente hacia el OE2)
# --------------------------------------------------------------------------
def construir_dataset_modelo(panel: pd.DataFrame) -> pd.DataFrame:
    """Predictores de la semana t contra la caja al inicio de la semana t+2.

    Se desplaza el objetivo dos semanas hacia adelante para que todos los
    predictores estén disponibles en el momento de predecir. Las dos últimas
    semanas quedan sin objetivo y se descartan (n = 155).
    """
    df = panel[config.COLUMNAS_ID + config.PREDICTORES + [config.TARGET,
                                                          "tasa_cobertura",
                                                          config.ETIQUETA,
                                                          config.ETIQUETA_BINARIA]].copy()
    df[config.TARGET_MODELO] = panel["caja_inicio_semana"].shift(-config.HORIZONTE)
    df["semana_objetivo"] = panel["semana_id"].shift(-config.HORIZONTE)
    df["fecha_objetivo"] = pd.to_datetime(panel["fecha_inicio"]).shift(-config.HORIZONTE)
    df = df.dropna(subset=[config.TARGET_MODELO]).reset_index(drop=True)
    return df


# --------------------------------------------------------------------------
# Panel semana x rubro (para el análisis por categoría de producto del OE1)
# --------------------------------------------------------------------------
def construir_panel_rubro(datos: pd.DataFrame) -> pd.DataFrame:
    """Detalle semana x rubro: composición de la canasta y su margen."""
    d = agregar_llave_semanal(datos, config.COL_FECHA_OC)
    d["costo_linea"] = d["TOTAL COMPRA"].fillna(0)
    d["venta_linea"] = d["TOTAL VENTA + IGV"].fillna(0)
    d["lead_time_limpio"] = d["LEAD TIME"].clip(lower=0)
    g = d.groupby(["semana_id", "anio", "semana_num", "RUBRO"], observed=True)
    pr = pd.DataFrame({
        "compra_soles": g["costo_linea"].sum(),
        "venta_soles": g["venta_linea"].sum(),
        "utilidad_soles": g["UTILIDAD"].sum(),
        "n_oc": g["OC"].nunique(),
        "n_lineas": g.size(),
        "lead_time_prom": g["lead_time_limpio"].mean(),
    }).reset_index()
    pr["margen_pct"] = np.where(pr["venta_soles"] > 0,
                                100 * pr["utilidad_soles"] / pr["venta_soles"], np.nan)
    total = pr.groupby("semana_id")["compra_soles"].transform("sum")
    pr["share_compra"] = np.where(total > 0, pr["compra_soles"] / total, 0.0)
    return pr.sort_values(["anio", "semana_num", "compra_soles"],
                          ascending=[True, True, False]).reset_index(drop=True)
