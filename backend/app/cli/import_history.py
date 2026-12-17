from __future__ import annotations

import argparse
import hashlib
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import select

from app.db.models import (
    RawOrder,
    User,
    WeeklyFeature,
    WeeklyFile,
    WeeklyFileStatus,
)
from app.db.session import get_session
from app.ml.feature_schema import PREDICTORAS, TARGET

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_ORDERS = PROJECT_ROOT / "data" / "interim" / "datos_depurados.csv"
DEFAULT_PANEL = PROJECT_ROOT / "data" / "processed" / "panel_modelo.csv"


def _first_value(series: pd.Series) -> Any:
    values = series.dropna()
    return values.iloc[0] if len(values) else None


def _json_value(value: Any) -> Any:
    if pd.isna(value):
        return None
    if hasattr(value, "item"):
        return value.item()
    return value


def _week_key(value: pd.Timestamp) -> tuple[str, pd.Timestamp, pd.Timestamp]:
    iso = value.isocalendar()
    week_iso = f"{iso.year}-S{iso.week:02d}"
    start = value - timedelta(days=int(value.weekday()))
    return week_iso, start, start + timedelta(days=6)


def _load_orders(orders_path: Path, admin_id) -> tuple[int, int]:
    source_hash = hashlib.sha256(orders_path.read_bytes()).hexdigest()
    orders = pd.read_csv(orders_path)
    orders["FECHA O/C"] = pd.to_datetime(orders["FECHA O/C"], errors="coerce")
    orders["FECHA ENTREGA"] = pd.to_datetime(orders["FECHA ENTREGA"], errors="coerce")
    orders = orders.dropna(subset=["OC", "FECHA O/C"]).copy()
    weeks = orders["FECHA O/C"].map(_week_key)
    orders["week_iso"] = weeks.map(lambda item: item[0])
    orders["week_start"] = weeks.map(lambda item: item[1])
    orders["week_end"] = weeks.map(lambda item: item[2])
    orders["TOTAL COMPRA"] = orders["TOTAL COMPRA"].fillna(0)
    orders["TOTAL VENTA + IGV"] = orders["TOTAL VENTA + IGV"].fillna(0)
    orders["UTILIDAD"] = orders["UTILIDAD"].fillna(0)

    weekly_groups = orders.groupby("week_iso", sort=True)
    created_files = 0
    created_orders = 0

    with get_session() as session:
        existing_files = {
            item.week_iso: item
            for item in session.scalars(select(WeeklyFile).where(WeeklyFile.version == 1)).all()
        }
        new_weeks = []
        for week_iso, week_rows in weekly_groups:
            if week_iso not in existing_files:
                new_weeks.append((week_iso, week_rows))

        new_files: dict[str, WeeklyFile] = {}
        for week_iso, week_rows in new_weeks:
            week_start = week_rows["week_start"].iloc[0].date()
            week_end = week_rows["week_end"].iloc[0].date()
            weekly_file = WeeklyFile(
                week_iso=week_iso,
                week_start=week_start,
                week_end=week_end,
                version=1,
                original_filename=orders_path.name,
                content_hash=hashlib.sha256(f"{source_hash}:{week_iso}".encode()).hexdigest(),
                file_size_bytes=orders_path.stat().st_size,
                storage_path=str(orders_path),
                status=WeeklyFileStatus.PROCESSED,
                uploaded_by=admin_id,
                processed_at=datetime.now(UTC),
            )
            session.add(weekly_file)
            new_files[week_iso] = weekly_file
            created_files += 1
        session.flush()

        for week_iso, week_rows in new_weeks:
            weekly_file = new_files[week_iso]
            for oc, lines in week_rows.groupby("OC", sort=True):
                session.add(
                    RawOrder(
                        weekly_file_id=weekly_file.id,
                        external_order_id=str(oc),
                        category=str(_first_value(lines["RUBRO"]) or "SIN RUBRO"),
                        supplier=(
                            str(_first_value(lines["PROVEEDOR"]))
                            if _first_value(lines["PROVEEDOR"]) is not None
                            else None
                        ),
                        order_date=lines["FECHA O/C"].min().date(),
                        required_date=(
                            lines["FECHA ENTREGA"].min().date()
                            if lines["FECHA ENTREGA"].notna().any()
                            else None
                        ),
                        cost=float(lines["TOTAL COMPRA"].sum()),
                        sale_amount=float(lines["TOTAL VENTA + IGV"].sum()),
                        margin=float(lines["UTILIDAD"].sum()),
                        payment_terms=(
                            str(_first_value(lines["TIPO DE COMPRA"]))
                            if _first_value(lines["TIPO DE COMPRA"]) is not None
                            else None
                        ),
                        raw_payload={
                            "line_count": int(len(lines)),
                            "rubros": sorted(
                                {str(value) for value in lines["RUBRO"].dropna().tolist()}
                            ),
                        },
                    )
                )
                created_orders += 1
        session.commit()
    return created_files, created_orders


def _load_features(panel_path: Path) -> int:
    panel = pd.read_csv(panel_path)
    missing = [column for column in (*PREDICTORAS, TARGET) if column not in panel]
    if missing:
        raise SystemExit(f"Faltan columnas en el panel: {missing}")

    created = 0
    with get_session() as session:
        existing_weeks = set(session.scalars(select(WeeklyFeature.week_iso)).all())
        for row in panel.itertuples(index=False):
            week_iso = str(row.semana_id)
            if week_iso in existing_weeks:
                continue
            features = {column: _json_value(getattr(row, column)) for column in PREDICTORAS}
            session.add(
                WeeklyFeature(
                    week_iso=week_iso,
                    week_start=pd.Timestamp(row.fecha_inicio).date(),
                    week_end=pd.Timestamp(row.fecha_fin).date(),
                    features=features,
                    target_cash=(
                        None if pd.isna(getattr(row, TARGET)) else float(getattr(row, TARGET))
                    ),
                    target_week_iso=(
                        None if pd.isna(row.semana_objetivo) else str(row.semana_objetivo)
                    ),
                )
            )
            created += 1
        session.commit()
    return created


def main() -> None:
    parser = argparse.ArgumentParser(description="Importa el historial a Neon.")
    parser.add_argument("--orders", type=Path, default=DEFAULT_ORDERS)
    parser.add_argument("--panel", type=Path, default=DEFAULT_PANEL)
    args = parser.parse_args()

    with get_session() as session:
        admin = session.scalar(select(User).where(User.username == "admin"))
        if admin is None:
            raise SystemExit("Primero ejecuta el seed del administrador.")
        admin_id = admin.id

    files, orders = _load_orders(args.orders, admin_id)
    features = _load_features(args.panel)
    print(
        f"Importación terminada: {files} archivos semanales, "
        f"{orders} órdenes, {features} semanas de features."
    )


if __name__ == "__main__":
    main()
