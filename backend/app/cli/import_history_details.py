from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import func, select

from app.db.models import (
    RawOrderLine,
    WeeklyCash,
    WeeklyFile,
)
from app.db.session import get_session

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_ORDERS = PROJECT_ROOT / "data" / "interim" / "datos_depurados.csv"
DEFAULT_EXCEL = PROJECT_ROOT / "DATASET_GRUPO_CIMENTA_2024_2026.xlsx"


def _first_value(series: pd.Series) -> Any:
    values = series.dropna()
    return values.iloc[0] if len(values) else None


def _json_value(value: Any) -> Any:
    if pd.isna(value):
        return None
    if hasattr(value, "item"):
        return value.item()
    return value


def _week_iso(value: pd.Timestamp) -> str:
    iso = value.isocalendar()
    return f"{iso.year}-S{iso.week:02d}"


def _load_weekly_files(session) -> dict[str, WeeklyFile]:
    return {
        item.week_iso: item
        for item in session.scalars(select(WeeklyFile).where(WeeklyFile.version == 1)).all()
    }


def _import_lines(session, orders_path: Path, files: dict[str, WeeklyFile]) -> int:
    orders = pd.read_csv(orders_path)
    orders["FECHA O/C"] = pd.to_datetime(orders["FECHA O/C"], errors="coerce")
    orders["FECHA ENTREGA"] = pd.to_datetime(orders["FECHA ENTREGA"], errors="coerce")
    orders = orders.dropna(subset=["OC", "FECHA O/C"]).copy()
    orders["week_iso"] = orders["FECHA O/C"].map(_week_iso)
    orders["OC"] = orders["OC"].astype(str)

    for column in ("TOTAL COMPRA", "TOTAL VENTA + IGV", "UTILIDAD"):
        orders[column] = pd.to_numeric(orders[column], errors="coerce").fillna(0)
    lead_time = pd.to_numeric(orders["LEAD TIME"], errors="coerce")
    date_diff = (orders["FECHA ENTREGA"] - orders["FECHA O/C"]).dt.days
    orders["lead_time_days"] = lead_time.fillna(date_diff)
    orders["deferred_days"] = pd.to_numeric(orders["DIAS_DIFERIDOS"], errors="coerce")
    orders["quantity"] = pd.to_numeric(orders["CANTIDAD"], errors="coerce")
    orders["line_number"] = orders.groupby(["week_iso", "OC"], sort=False).cumcount() + 1

    created = 0
    for week_iso, rows in orders.groupby("week_iso", sort=True):
        weekly_file = files.get(week_iso)
        if weekly_file is None:
            continue
        existing = session.scalar(
            select(func.count())
            .select_from(RawOrderLine)
            .where(RawOrderLine.weekly_file_id == weekly_file.id)
        )
        if existing:
            continue
        for record in rows.to_dict("records"):
            session.add(
                RawOrderLine(
                    weekly_file_id=weekly_file.id,
                    external_order_id=str(record["OC"]),
                    line_number=int(record["line_number"]),
                    client=_optional_text(record.get("CLIENTE")),
                    category=_optional_text(record.get("RUBRO")),
                    supplier=_optional_text(record.get("PROVEEDOR")),
                    material=_optional_text(record.get("MATERIAL")),
                    order_date=pd.Timestamp(record["FECHA O/C"]).date(),
                    required_date=(
                        pd.Timestamp(record["FECHA ENTREGA"]).date()
                        if not pd.isna(record["FECHA ENTREGA"])
                        else None
                    ),
                    lead_time_days=_optional_number(record.get("lead_time_days")),
                    deferred_days=_optional_number(record.get("deferred_days")),
                    payment_terms=_optional_text(record.get("TIPO DE COMPRA")),
                    cost=float(record["TOTAL COMPRA"]),
                    sale_amount=float(record["TOTAL VENTA + IGV"]),
                    margin=float(record["UTILIDAD"]),
                    quantity=_optional_number(record.get("quantity")),
                    unit=_optional_text(record.get("UM")),
                    raw_payload={
                        "oc": str(record["OC"]),
                        "line_number": int(record["line_number"]),
                    },
                )
            )
            created += 1
    return created


def _import_cash(session, excel_path: Path, files: dict[str, WeeklyFile]) -> int:
    cash = pd.read_excel(excel_path, sheet_name="CAJA DIARIA", header=3)
    cash["FECHA"] = pd.to_datetime(cash["FECHA"], errors="coerce")
    cash = cash.dropna(subset=["FECHA"]).copy()
    cash["week_iso"] = cash["FECHA"].map(_week_iso)
    for column in ("DINERO EN CUENTA", "CUENTAS POR COBRAR", "CUENTAS POR PAGAR"):
        cash[column] = pd.to_numeric(cash[column], errors="coerce").fillna(0)

    created = 0
    for week_iso, rows in cash.groupby("week_iso", sort=True):
        weekly_file = files.get(week_iso)
        if weekly_file is None:
            continue
        existing = session.scalar(
            select(func.count())
            .select_from(WeeklyCash)
            .where(WeeklyCash.weekly_file_id == weekly_file.id)
        )
        if existing:
            continue
        for record in rows.to_dict("records"):
            session.add(
                WeeklyCash(
                    weekly_file_id=weekly_file.id,
                    cash_date=pd.Timestamp(record["FECHA"]).date(),
                    cash_balance=float(record["DINERO EN CUENTA"]),
                    accounts_receivable=float(record["CUENTAS POR COBRAR"]),
                    accounts_payable=float(record["CUENTAS POR PAGAR"]),
                )
            )
            created += 1
    return created


def _optional_text(value: Any) -> str | None:
    value = _json_value(value)
    return None if value is None else str(value)


def _optional_number(value: Any) -> float | None:
    value = _json_value(value)
    return None if value is None else float(value)


def main() -> None:
    parser = argparse.ArgumentParser(description="Importa líneas y caja histórica.")
    parser.add_argument("--orders", type=Path, default=DEFAULT_ORDERS)
    parser.add_argument("--excel", type=Path, default=DEFAULT_EXCEL)
    args = parser.parse_args()

    with get_session() as session:
        files = _load_weekly_files(session)
        lines = _import_lines(session, args.orders, files)
        cash = _import_cash(session, args.excel, files)
        session.commit()
    print(f"Detalle histórico importado: {lines} líneas, {cash} registros de caja.")


if __name__ == "__main__":
    main()
