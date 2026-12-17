from __future__ import annotations

from typing import Any

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import (
    RawOrder,
    RawOrderLine,
    WeeklyCash,
    WeeklyFeature,
    WeeklyFile,
)
from app.ml.weekly_features import build_weekly_features


def _text(value: Any) -> str | None:
    if value is None or pd.isna(value):
        return None
    text = str(value).strip()
    return text or None


def _number(value: Any) -> float | None:
    if value is None or pd.isna(value):
        return None
    return float(value)


def _date(value: Any):
    if value is None or pd.isna(value):
        return None
    return pd.Timestamp(value).date()


def _first(values: pd.Series) -> Any:
    clean = values.dropna()
    return clean.iloc[0] if len(clean) else None


def _persist_lines(session: Session, weekly_file_id, orders: pd.DataFrame) -> int:
    frame = orders.copy()
    frame["line_number"] = frame.groupby("OC", sort=False).cumcount() + 1
    for record in frame.to_dict("records"):
        session.add(
            RawOrderLine(
                weekly_file_id=weekly_file_id,
                external_order_id=str(record["OC"]),
                line_number=int(record["line_number"]),
                client=_text(record.get("CLIENTE")),
                category=_text(record.get("RUBRO")),
                supplier=_text(record.get("PROVEEDOR")),
                material=_text(record.get("MATERIAL")),
                order_date=_date(record.get("FECHA O/C")),
                required_date=_date(record.get("FECHA ENTREGA")),
                lead_time_days=_number(record.get("LEAD TIME")),
                deferred_days=_number(record.get("DIAS DIFERIDOS")),
                payment_terms=_text(record.get("TIPO DE COMPRA")),
                cost=float(record["TOTAL COMPRA"]),
                sale_amount=float(record["TOTAL VENTA + IGV"]),
                margin=float(record["UTILIDAD"]),
                quantity=_number(record.get("CANTIDAD")),
                unit=_text(record.get("UM")),
                raw_payload={
                    "oc": str(record["OC"]),
                    "line_number": int(record["line_number"]),
                },
            )
        )
    return len(frame)


def _persist_orders(session: Session, weekly_file_id, orders: pd.DataFrame) -> int:
    count = 0
    for oc, group in orders.groupby("OC", sort=True):
        required = group["FECHA ENTREGA"].dropna()
        session.add(
            RawOrder(
                weekly_file_id=weekly_file_id,
                external_order_id=str(oc),
                category=str(_first(group["RUBRO"]) or "SIN RUBRO"),
                supplier=_text(_first(group["PROVEEDOR"])),
                order_date=_date(group["FECHA O/C"].min()),
                required_date=_date(required.min()) if len(required) else None,
                cost=float(group["TOTAL COMPRA"].sum()),
                sale_amount=float(group["TOTAL VENTA + IGV"].sum()),
                margin=float(group["UTILIDAD"].sum()),
                payment_terms=_text(_first(group["TIPO DE COMPRA"])),
                raw_payload={
                    "line_count": int(len(group)),
                    "rubros": sorted({str(value) for value in group["RUBRO"].dropna().tolist()}),
                },
            )
        )
        count += 1
    return count


def _persist_cash(session: Session, weekly_file_id, cash: pd.DataFrame) -> int:
    for record in cash.to_dict("records"):
        session.add(
            WeeklyCash(
                weekly_file_id=weekly_file_id,
                cash_date=_date(record["FECHA"]),
                cash_balance=float(record["DINERO EN CUENTA"]),
                accounts_receivable=float(record["CUENTAS POR COBRAR"]),
                accounts_payable=float(record["CUENTAS POR PAGAR"]),
            )
        )
    return len(cash)


def _persist_features(
    session: Session,
    weekly_file: WeeklyFile,
    orders: pd.DataFrame,
    cash: pd.DataFrame,
) -> None:
    features = build_weekly_features(orders, cash)
    existing = session.scalar(
        select(WeeklyFeature).where(WeeklyFeature.week_iso == weekly_file.week_iso)
    )
    if existing is None:
        session.add(
            WeeklyFeature(
                week_iso=weekly_file.week_iso,
                week_start=weekly_file.week_start,
                week_end=weekly_file.week_end,
                features=features,
            )
        )
    else:
        existing.features = features
        existing.week_start = weekly_file.week_start
        existing.week_end = weekly_file.week_end


def persist_weekly_data(
    session: Session,
    weekly_file: WeeklyFile,
    orders: pd.DataFrame,
    cash: pd.DataFrame,
) -> tuple[int, int, int]:
    line_count = _persist_lines(session, weekly_file.id, orders)
    order_count = _persist_orders(session, weekly_file.id, orders)
    cash_count = _persist_cash(session, weekly_file.id, cash)
    _persist_features(session, weekly_file, orders, cash)
    session.flush()
    return line_count, order_count, cash_count
