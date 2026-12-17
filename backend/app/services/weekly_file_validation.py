from __future__ import annotations

import io
import re
from dataclasses import dataclass
from datetime import date, timedelta

import pandas as pd

ORDERS_SHEET = "PEDIDOS"
CASH_SHEET = "CAJA"
ORDERS_REQUIRED = (
    "OC",
    "CLIENTE",
    "RUBRO",
    "PROVEEDOR",
    "FECHA O/C",
    "FECHA ENTREGA",
    "LEAD TIME",
    "TOTAL COMPRA",
    "TOTAL VENTA + IGV",
    "UTILIDAD",
    "TIPO DE COMPRA",
    "DIAS_DIFERIDOS",
)
CASH_REQUIRED = (
    "FECHA",
    "DINERO EN CUENTA",
    "CUENTAS POR COBRAR",
    "CUENTAS POR PAGAR",
)
ORDER_NUMERIC = (
    "TOTAL COMPRA",
    "TOTAL VENTA + IGV",
    "UTILIDAD",
    "LEAD TIME",
    "DIAS_DIFERIDOS",
)
WEEK_PATTERN = re.compile(r"^\d{4}-S\d{2}$")


@dataclass
class WeeklyValidation:
    week_start: date
    week_end: date
    orders: pd.DataFrame
    cash: pd.DataFrame
    errors: list[str]

    @property
    def is_valid(self) -> bool:
        return not self.errors


def parse_week_iso(value: str) -> tuple[date, date]:
    if not WEEK_PATTERN.fullmatch(value):
        raise ValueError("Formato de semana inválido. Use YYYY-Snn, por ejemplo 2026-S02.")
    year_text, week_text = value.split("-S")
    start = date.fromisocalendar(int(year_text), int(week_text), 1)
    return start, start + timedelta(days=6)


def _read_sheet(content: bytes, sheet_name: str) -> pd.DataFrame:
    frame = pd.read_excel(io.BytesIO(content), sheet_name=sheet_name)
    frame.columns = [str(column).strip() for column in frame.columns]
    return frame


def _check_columns(frame: pd.DataFrame, required: tuple[str, ...], sheet: str) -> list[str]:
    missing = [column for column in required if column not in frame.columns]
    if missing:
        return [f"{sheet}: faltan columnas obligatorias: {', '.join(missing)}"]
    return []


def _validate_orders(
    frame: pd.DataFrame,
    week_iso: str,
    week_start: date,
    week_end: date,
) -> tuple[pd.DataFrame, list[str]]:
    errors = _check_columns(frame, ORDERS_REQUIRED, ORDERS_SHEET)
    if errors:
        return frame, errors
    if frame.empty:
        return frame, ["PEDIDOS: el archivo no contiene órdenes."]

    data = frame.copy()
    data["FECHA O/C"] = pd.to_datetime(data["FECHA O/C"], errors="coerce")
    data["FECHA ENTREGA"] = pd.to_datetime(data["FECHA ENTREGA"], errors="coerce")
    for column in ORDER_NUMERIC:
        data[column] = pd.to_numeric(data[column], errors="coerce")
    data["TIPO DE COMPRA"] = data["TIPO DE COMPRA"].astype(str).str.strip().str.upper()
    data["OC"] = data["OC"].astype("string").str.strip()

    for column in ("OC", "CLIENTE", "RUBRO", "PROVEEDOR", "TIPO DE COMPRA"):
        empty = data[column].isna() | data[column].astype(str).str.strip().eq("")
        if empty.any():
            errors.append(f"PEDIDOS: {int(empty.sum())} filas sin valor en {column}.")
    invalid_dates = data["FECHA O/C"].isna()
    if invalid_dates.any():
        errors.append(f"PEDIDOS: {int(invalid_dates.sum())} filas con fecha inválida.")
    for column in ORDER_NUMERIC:
        if data[column].isna().any():
            errors.append(
                f"PEDIDOS: {int(data[column].isna().sum())} filas con {column} no numérico."
            )
    invalid_type = ~data["TIPO DE COMPRA"].isin({"CONTADO", "CREDITO"})
    if invalid_type.any():
        errors.append(f"PEDIDOS: {int(invalid_type.sum())} filas con TIPO DE COMPRA no válido.")
    negative = data[["TOTAL COMPRA", "TOTAL VENTA + IGV", "DIAS_DIFERIDOS"]].lt(0).any(axis=1)
    if negative.any():
        errors.append(f"PEDIDOS: {int(negative.sum())} filas con valores negativos.")

    valid_dates = data["FECHA O/C"].dropna()
    outside = ~valid_dates.dt.date.between(week_start, week_end)
    if outside.any():
        errors.append(f"PEDIDOS: {int(outside.sum())} filas fuera de la semana {week_iso}.")
    invalid_orders = data["OC"].str.strip().eq("")
    if invalid_orders.any():
        errors.append("PEDIDOS: hay órdenes sin OC.")
    return data, errors


def _validate_cash(
    frame: pd.DataFrame,
    week_iso: str,
    week_start: date,
    week_end: date,
) -> tuple[pd.DataFrame, list[str]]:
    errors = _check_columns(frame, CASH_REQUIRED, CASH_SHEET)
    if errors:
        return frame, errors
    if frame.empty:
        return frame, ["CAJA: el archivo no contiene ningún día de caja."]

    data = frame.copy()
    data["FECHA"] = pd.to_datetime(data["FECHA"], errors="coerce")
    for column in CASH_REQUIRED[1:]:
        data[column] = pd.to_numeric(data[column], errors="coerce")
    if data["FECHA"].isna().any():
        errors.append(f"CAJA: {int(data['FECHA'].isna().sum())} filas con fecha inválida.")
    for column in CASH_REQUIRED[1:]:
        if data[column].isna().any():
            errors.append(f"CAJA: {int(data[column].isna().sum())} filas con {column} no numérico.")
    if data["FECHA"].dropna().duplicated().any():
        errors.append("CAJA: hay fechas duplicadas.")
    valid_dates = data["FECHA"].dropna()
    outside = ~valid_dates.dt.date.between(week_start, week_end)
    if outside.any():
        errors.append(f"CAJA: {int(outside.sum())} fechas fuera de la semana {week_iso}.")
    data = data.sort_values("FECHA").reset_index(drop=True)
    return data, errors


def validate_weekly_file(content: bytes, week_iso: str) -> WeeklyValidation:
    week_start, week_end = parse_week_iso(week_iso)
    errors: list[str] = []
    try:
        orders = _read_sheet(content, ORDERS_SHEET)
    except Exception as exc:
        orders = pd.DataFrame()
        errors.append(f"No se pudo leer la hoja {ORDERS_SHEET}: {exc}")
    try:
        cash = _read_sheet(content, CASH_SHEET)
    except Exception as exc:
        cash = pd.DataFrame()
        errors.append(f"No se pudo leer la hoja {CASH_SHEET}: {exc}")

    if errors:
        return WeeklyValidation(week_start, week_end, orders, cash, errors)
    orders, order_errors = _validate_orders(orders, week_iso, week_start, week_end)
    cash, cash_errors = _validate_cash(cash, week_iso, week_start, week_end)
    return WeeklyValidation(
        week_start,
        week_end,
        orders,
        cash,
        order_errors + cash_errors,
    )
