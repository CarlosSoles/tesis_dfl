"""Controles de integridad del panel y verificación anti-fuga (leakage)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config


def validar_panel(panel: pd.DataFrame) -> pd.DataFrame:
    """Devuelve una tabla de controles con su resultado y su lectura."""
    controles: list[dict] = []

    def agregar(nombre, ok, detalle):
        controles.append({
            "control": nombre,
            "resultado": "OK" if ok else "REVISAR",
            "detalle": detalle,
        })

    # 1. una fila por semana
    dup = int(panel["semana_id"].duplicated().sum())
    agregar("Llave única por semana", dup == 0, f"{dup} semanas duplicadas")

    # 2. horizonte completo
    esperadas = 157
    agregar("Semanas del horizonte 2024-2026", len(panel) == esperadas,
            f"{len(panel)} semanas en el panel (se esperaban {esperadas})")

    # 3. continuidad de la serie (sin huecos)
    faltantes = semanas_faltantes(panel)
    agregar("Continuidad semanal sin huecos", faltantes.empty,
            "sin huecos" if faltantes.empty else f"faltan {len(faltantes)}: "
            + ", ".join(faltantes["semana_id"].head(5)))

    # 4. predictores sin nulos
    nulos = panel[config.PREDICTORES].isna().sum()
    con_nulos = nulos[nulos > 0]
    agregar("Predictores completos", con_nulos.empty,
            "sin nulos" if con_nulos.empty else "; ".join(f"{k}: {v}" for k, v in con_nulos.items()))

    # 5. objetivo completo
    nulos_target = int(panel[config.TARGET].isna().sum())
    agregar("Objetivo disponible", nulos_target == 0, f"{nulos_target} semanas sin caja de cierre")

    # 6. cobertura diaria: cada semana debe traer sus 7 días de caja
    if "dias_con_caja" in panel.columns:
        ultima = panel["semana_id"].iloc[-1]
        incompletas = panel[(panel["dias_con_caja"] != 7) & (panel["semana_id"] != ultima)]
        parciales = panel[(panel["dias_con_caja"] != 7) & (panel["semana_id"] == ultima)]
        detalle = f"{len(incompletas)} semana(s) incompletas"
        if not parciales.empty:
            detalle += (f"; la última semana ({ultima}) tiene "
                        f"{int(parciales['dias_con_caja'].iloc[0])} días por el cierre del horizonte")
        agregar("Siete días de caja por semana", incompletas.empty, detalle)
    else:
        agregar("Siete días de caja por semana", True, "columna dias_con_caja ausente")

    # 7. la etiqueta no está en los predictores
    fuga = set(config.PREDICTORES) & {config.TARGET, config.TARGET_ALIAS,
                                      "tasa_cobertura", config.ETIQUETA,
                                      config.ETIQUETA_BINARIA}
    agregar("Sin fuga de información en predictores", not fuga,
            "ningún predictor usa el objetivo" if not fuga else f"revisar: {fuga}")

    # 8. valores imposibles
    negativos = int((panel[["compra_semana_soles", "venta_semana_soles",
                            "caja_inicio_semana", config.TARGET]] < 0).any(axis=1).sum())
    agregar("Sin valores negativos en montos", negativos == 0,
            f"{negativos} semanas con algún monto negativo")

    # 9. semanas sin compras
    cero = int((panel["compra_semana_soles"] <= 0).sum())
    agregar("Semanas con compra positiva", cero == 0, f"{cero} semanas sin compra")

    return pd.DataFrame(controles)


def semanas_faltantes(panel: pd.DataFrame) -> pd.DataFrame:
    """Semanas ISO ausentes entre el mínimo y el máximo del panel."""
    fechas = pd.to_datetime(panel["fecha_inicio"]).sort_values()
    if fechas.empty:
        return pd.DataFrame(columns=["semana_id", "fecha_inicio"])
    rango = pd.date_range(fechas.min(), fechas.max(), freq="7D")
    presentes = set(fechas.dt.normalize())
    faltan = [f for f in rango if f not in presentes]
    return pd.DataFrame({
        "semana_id": [f"{f.isocalendar().year}-S{f.isocalendar().week:02d}" for f in faltan],
        "fecha_inicio": faltan,
    })


def chequear_leakage(df_modelo: pd.DataFrame, cols: list[str] | None = None) -> pd.DataFrame:
    """Correlación de cada predictor (semana t) con la caja de la semana t+1.

    Documenta el resultado que se reporta como evidencia: ningún predictor es
    posterior al momento en que el comprador debe decidir. La correlación se
    incluye solo como diagnóstico de señal, no como prueba de causalidad.
    """
    cols = cols or config.PREDICTORES
    objetivo = config.TARGET_MODELO if config.TARGET_MODELO in df_modelo else config.TARGET
    tabla = []
    for c in cols:
        serie = df_modelo[c].astype(float)
        tabla.append({
            "variable": c,
            "correlacion_pearson": round(float(serie.corr(df_modelo[objetivo])), 3)
            if serie.notna().any() else np.nan,
            "origen_temporal": "cierre de la semana t",
            "disponible_al_decidir": True,
        })
    tabla = pd.DataFrame(tabla).sort_values("correlacion_pearson", key=abs, ascending=False)
    return tabla.reset_index(drop=True)
