"""Carga de las tres hojas del libro de Grupo Cimenta.

Los encabezados del Excel no están en la fila 1, por eso cada función conoce
su propia fila de arranque (ver `config.HEADER_*`).
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from . import config


def _normalizar_columnas(df: pd.DataFrame) -> pd.DataFrame:
    """Quita espacios sobrantes de los nombres de columna."""
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    return df


def cargar_data_general(ruta=None) -> pd.DataFrame:
    """Hoja DATA GENERAL: una fila por línea de orden de compra."""
    ruta = ruta or config.RAW_FILE
    df = pd.read_excel(ruta, sheet_name=config.HOJA_DATOS, header=config.HEADER_DATOS)
    return _normalizar_columnas(df)


def cargar_caja_diaria(ruta=None) -> pd.DataFrame:
    """Hoja CAJA DIARIA: saldo diario de caja, CxC y CxP (1 096 días)."""
    ruta = ruta or config.RAW_FILE
    df = pd.read_excel(ruta, sheet_name=config.HOJA_CAJA, header=config.HEADER_CAJA)
    df = _normalizar_columnas(df)
    df = df.rename(columns={
        "DINERO EN CUENTA": "caja",
        "CUENTAS POR COBRAR": "cxc",
        "CUENTAS POR PAGAR": "cxp",
        "FECHA": "fecha",
    })
    df["fecha"] = pd.to_datetime(df["fecha"], errors="coerce")
    return df.dropna(subset=["fecha"]).sort_values("fecha").reset_index(drop=True)


def cargar_parametros(ruta=None) -> dict:
    """Hoja PARAMETROS en un diccionario plano (clave -> valor).

    Se lee sin encabezado porque la hoja mezcla títulos, tabla de parámetros y
    tabla de escenarios en la misma columna.
    """
    ruta = ruta or config.RAW_FILE
    crudo = pd.read_excel(ruta, sheet_name=config.HOJA_PARAMS, header=None)
    params: dict[str, object] = {}
    for _, fila in crudo.iterrows():
        clave, valor = fila.iloc[0], fila.iloc[1]
        if isinstance(clave, str) and pd.notna(valor):
            params[clave.strip()] = valor
    return params


# --------------------------------------------------------------------------
# Persistencia de tablas planas (parquet si hay motor, CSV si no)
# --------------------------------------------------------------------------
def guardar_plano(df: pd.DataFrame, base) -> "Path":
    """Guarda el DataFrame en <base>.parquet o, si no hay motor, en <base>.csv."""
    base = Path(base)
    try:
        destino = base.with_suffix(".parquet")
        df.to_parquet(destino, index=False)
        return destino
    except Exception:
        destino = base.with_suffix(".csv")
        df.to_csv(destino, index=False, encoding="utf-8-sig")
        return destino


def cargar_plano(base) -> pd.DataFrame:
    """Lee <base>.parquet o <base>.csv, el que exista."""
    base = Path(base)
    for sufijo, lector in ((".parquet", pd.read_parquet),
                           (".csv", lambda p: pd.read_csv(p))):
        ruta = base.with_suffix(sufijo)
        if ruta.exists():
            return lector(ruta)
    raise FileNotFoundError(
        f"No se encontró {base.name}.parquet ni {base.name}.csv. "
        f"Ejecuta primero los notebooks 01 a 03.")
