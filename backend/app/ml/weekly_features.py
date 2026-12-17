from __future__ import annotations

from typing import Any

import pandas as pd

from app.ml.feature_schema import PREDICTORAS


def _number(value: Any) -> float | None:
    if value is None or pd.isna(value):
        return None
    return float(value)


def build_weekly_features(
    orders: pd.DataFrame,
    cash: pd.DataFrame,
) -> dict[str, float | int | None]:
    data = orders.copy()
    data["lead_time"] = pd.to_numeric(data["LEAD TIME"], errors="coerce").clip(lower=0)
    compra = float(data["TOTAL COMPRA"].fillna(0).sum())
    venta = float(data["TOTAL VENTA + IGV"].fillna(0).sum())
    utilidad = float(data["UTILIDAD"].fillna(0).sum())
    n_oc = int(data["OC"].nunique())

    by_category = data.groupby("RUBRO", observed=True)["TOTAL COMPRA"].sum()
    total_category = float(by_category.sum())
    if total_category > 0:
        shares = by_category / total_category
        hhi = float((shares**2).sum())
        top_share = float(shares.max() * 100)
    else:
        hhi = 0.0
        top_share = 0.0

    orders_by_oc = data.groupby("OC", observed=True)["TIPO DE COMPRA"].first()
    pct_credit = float(orders_by_oc.eq("CREDITO").mean() * 100) if len(orders_by_oc) else None

    cash_sorted = cash.sort_values("FECHA")
    first_cash = cash_sorted.iloc[0]
    features: dict[str, float | int | None] = {
        "compra_semana_soles": compra,
        "venta_semana_soles": venta,
        "utilidad_semana_soles": utilidad,
        "margen_pct": (100 * utilidad / venta) if venta > 0 else None,
        "n_oc": n_oc,
        "ticket_promedio_oc": (compra / n_oc) if n_oc > 0 else None,
        "lead_time_prom": _number(data["lead_time"].mean()),
        "lead_time_p90": _number(data["lead_time"].quantile(0.90)),
        "pct_oc_credito": pct_credit,
        "dias_diferidos_prom": _number(data["DIAS_DIFERIDOS"].mean()),
        "n_rubros_activos": int(data["RUBRO"].nunique()),
        "hhi_rubro": hhi,
        "pct_compra_rubro_top": top_share,
        "n_clientes_activos": int(data["CLIENTE"].nunique()),
        "n_proveedores_activos": int(data["PROVEEDOR"].nunique()),
        "caja_inicio_semana": float(first_cash["DINERO EN CUENTA"]),
        "cxc_inicio_semana": float(first_cash["CUENTAS POR COBRAR"]),
        "cxp_inicio_semana": float(first_cash["CUENTAS POR PAGAR"]),
    }
    return {column: features[column] for column in PREDICTORAS}
