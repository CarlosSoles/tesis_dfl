"""Reglas de depuración del dataset crudo, con bitácora de trazabilidad.

Cada regla reporta cuántas filas toca, qué acción tomó y por qué. La bitácora
es la evidencia que exige el OE1 ("documentar estas reglas de depuración asegura
trazabilidad y reproducibilidad", sección 2.4.4 de la tesis).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config


def _entrada(regla: str, descripcion: str, accion: str, justificacion: str,
             antes: int, despues: int) -> dict:
    return {
        "regla": regla,
        "descripcion": descripcion,
        "accion": accion,
        "justificacion": justificacion,
        "filas_antes": antes,
        "filas_despues": despues,
        "filas_afectadas": max(antes - despues, 0),
    }


def normalizar_texto(df: pd.DataFrame) -> pd.DataFrame:
    """Recorta espacios y unifica mayúsculas en las columnas categóricas.

    No toca las columnas de fecha: convertirlas a texto antes de parsearlas
    rompe el reconocimiento del formato y produce valores nulos silenciosos.
    """
    df = df.copy()
    columnas_texto = [
        c for c in df.columns
        if df[c].dtype == "object" or str(df[c].dtype) == "string"
    ]
    for col in columnas_texto:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            continue
        df[col] = (
            df[col].astype("string")
            .str.replace(r"\s+", " ", regex=True)
            .str.strip()
        )
    return df


def depurar_datos_generales(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Aplica las reglas R01–R09 y devuelve (dataset depurado, bitácora)."""
    bitacora: list[dict] = []
    n0 = len(df)
    df = df.copy()

    # Fechas primero: se convierten antes de normalizar el texto para no perder
    # el formato original de la columna.
    df[config.COL_FECHA_OC] = pd.to_datetime(df[config.COL_FECHA_OC], errors="coerce")
    df[config.COL_FECHA_ENTREGA] = pd.to_datetime(
        df[config.COL_FECHA_ENTREGA], errors="coerce", dayfirst=True)

    df = normalizar_texto(df)

    # R01 — duplicados exactos
    antes = len(df)
    df = df.drop_duplicates()
    bitacora.append(_entrada(
        "R01", "Duplicados exactos de fila", "se eliminan",
        "Una línea repetida infla la compra y la venta de la semana.",
        antes, len(df)))

    # R02 — OC sin identificador
    antes = len(df)
    df = df[df["OC"].notna() & (df["OC"].astype("string").str.len() > 0)]
    bitacora.append(_entrada(
        "R02", "Líneas sin número de orden de compra", "se eliminan",
        "Sin OC no se puede agregar por orden ni auditar la decisión.",
        antes, len(df)))

    # R03 — cantidad no positiva
    antes = len(df)
    df = df[df["CANTIDAD"] > 0]
    bitacora.append(_entrada(
        "R03", "Cantidad menor o igual a cero", "se eliminan",
        "Una línea con cantidad nula no representa movimiento comercial real.",
        antes, len(df)))

    # R04 — compra faltante: imputación en cascada y trazable
    # El precio de compra es unitario: TOTAL COMPRA = precio x cantidad (ratio 1,00
    # verificado en las 8 349 líneas que sí tienen precio).
    nulos_compra = int(df["TOTAL COMPRA"].isna().sum())
    df["metodo_imputacion_compra"] = ""
    if nulos_compra:
        precio_ref = (df.dropna(subset=["PRECIO DE COMPRA + IGV"])
                        .groupby("MATERIAL")["PRECIO DE COMPRA + IGV"]
                        .median())
        faltante = df["TOTAL COMPRA"].isna()

        # (1) precio unitario de la propia línea
        con_precio = faltante & df["PRECIO DE COMPRA + IGV"].notna()
        df.loc[con_precio, "TOTAL COMPRA"] = (
            df.loc[con_precio, "PRECIO DE COMPRA + IGV"] * df.loc[con_precio, "CANTIDAD"])
        df.loc[con_precio, "metodo_imputacion_compra"] = "precio de la línea"

        # (2) precio de referencia del mismo material
        falta_2 = faltante & df["TOTAL COMPRA"].isna()
        precio_material = df.loc[falta_2, "MATERIAL"].map(precio_ref)
        con_material = falta_2 & precio_material.notna()
        df.loc[con_material, "TOTAL COMPRA"] = (
            precio_material[con_material] * df.loc[con_material, "CANTIDAD"])
        df.loc[con_material, "metodo_imputacion_compra"] = "precio mediano del material"

        # (3) identidad contable: compra = venta - utilidad
        falta_3 = faltante & df["TOTAL COMPRA"].isna()
        con_margen = falta_3 & df["TOTAL VENTA + IGV"].notna()
        df.loc[con_margen, "TOTAL COMPRA"] = (
            df.loc[con_margen, "TOTAL VENTA + IGV"] - df.loc[con_margen, "UTILIDAD"])
        df.loc[con_margen, "metodo_imputacion_compra"] = "venta menos utilidad"

        df.loc[df["TOTAL COMPRA"].isna(), "metodo_imputacion_compra"] = "sin imputación"

    df["compra_imputada"] = df["metodo_imputacion_compra"] != ""
    bitacora.append(_entrada(
        "R04", "Compra total nula", "se imputa en cascada (precio de línea, precio del material, venta - utilidad)",
        "Descartarlas perdería ventas reales; sin compra no se puede calcular la restricción "
        "de caja ni el margen. El método aplicado queda registrado por línea.",
        0, 0) | {"filas_afectadas": int(df["compra_imputada"].sum())})

    # R05 — rubro faltante: imputación por MATERIAL GENERAL
    df["rubro_imputado"] = df["RUBRO"].isna()
    mapa = (df.dropna(subset=["RUBRO"])
              .groupby("MATERIAL GENERAL")["RUBRO"]
              .agg(lambda s: s.mode().iloc[0] if not s.mode().empty else np.nan)
              .to_dict())
    df["RUBRO"] = df["RUBRO"].fillna(df["MATERIAL GENERAL"].map(mapa))
    df["RUBRO"] = df["RUBRO"].fillna("SIN CLASIFICAR")
    bitacora.append(_entrada(
        "R05", "Rubro sin clasificar", "se imputa por MATERIAL GENERAL o 'SIN CLASIFICAR'",
        "El rubro es una de las dimensiones de análisis del OE1; perder la fila "
        "rompería el panel semana x rubro.",
        0, 0) | {"filas_afectadas": int(df["rubro_imputado"].sum())})

    # R06 — fechas de entrega no parseables
    no_parseables = int(df[config.COL_FECHA_ENTREGA].isna().sum())
    bitacora.append(_entrada(
        "R06", "Fecha de entrega no interpretable", "se conserva la fila y la fecha queda vacía",
        "La compra y la venta siguen siendo válidas; solo se pierde el cálculo "
        "de atraso de esa línea.",
        0, 0) | {"filas_afectadas": no_parseables})

    # R07 — fechas fuera del horizonte del estudio
    antes = len(df)
    limite_inf = pd.Timestamp("2024-01-01")
    limite_sup = pd.Timestamp("2026-12-31")
    dentro = (df[config.COL_FECHA_OC].between(limite_inf, limite_sup))
    df = df[dentro.fillna(False)]
    bitacora.append(_entrada(
        "R07", "Fecha de orden fuera del horizonte 2024-2026", "se eliminan",
        "El estudio está delimitado al período 2024-2026 (sección 2.5).",
        antes, len(df)))

    # R08 — lead time negativo (artefacto de registro)
    df["lead_time_atipico"] = df["LEAD TIME"] < 0
    bitacora.append(_entrada(
        "R08", "Lead time negativo", "se marca y se acota a 0 en la agregación",
        "Un plazo negativo no existe; se presume registro de fecha de entrega "
        "anterior a la orden.",
        0, 0) | {"filas_afectadas": int(df["lead_time_atipico"].sum())})

    # R09 — estatus de entrega
    df["entregado"] = df["ESTATUS"].eq("ENTREGADO")
    bitacora.append(_entrada(
        "R09", "Órdenes no entregadas", "se marcan con la bandera `entregado`",
        "Se conservan porque la compra ya ocurrió; la bandera permite medir el "
        "nivel de atención de pedidos.",
        0, 0) | {"filas_afectadas": int((~df["entregado"]).sum())})

    log = pd.DataFrame(bitacora)
    log["filas_finales"] = len(df)
    return df.reset_index(drop=True), log


def resumen_nulos(df: pd.DataFrame) -> pd.DataFrame:
    """Perfil de nulos por columna, ordenado de mayor a menor."""
    perfil = pd.DataFrame({
        "columna": df.columns,
        "nulos": [int(df[c].isna().sum()) for c in df.columns],
    })
    perfil["pct_nulos"] = (perfil["nulos"] / len(df) * 100).round(2)
    perfil["dtype"] = [str(df[c].dtype) for c in df.columns]
    return perfil.sort_values("nulos", ascending=False).reset_index(drop=True)
