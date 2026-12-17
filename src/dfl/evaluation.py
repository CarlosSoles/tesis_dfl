"""Métricas de predicción, métricas de decisión y contraste estadístico."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats


def metricas_prediccion(y, y_hat):
    y = np.asarray(y, dtype=float)
    y_hat = np.asarray(y_hat, dtype=float)
    residuo = y - y_hat
    sst = float(((y - y.mean()) ** 2).sum())
    return {
        "n": int(y.size),
        "rmse": float(np.sqrt(np.mean(residuo ** 2))),
        "mae": float(np.mean(np.abs(residuo))),
        "r2": float(1 - (residuo ** 2).sum() / sst) if sst > 0 else np.nan,
        "sesgo": float(residuo.mean()),
        "mape": float(np.mean(np.abs(residuo) / np.where(y == 0, np.nan, y))) * 100,
    }


def contraste_pareado(a, b, etiqueta_a="A", etiqueta_b="B", n_bootstrap=5000, semilla=42):
    """Prueba pareada por semana: t de Student, Wilcoxon y bootstrap del IC."""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    dif = a - b
    dif = dif[~np.isnan(dif)]
    n = dif.size

    if n > 1 and np.allclose(dif, 0):
        # series idénticas: no hay contraste posible
        return pd.DataFrame([{
            "comparacion": f"{etiqueta_a} - {etiqueta_b}", "n_semanas": n,
            "diferencia_media": 0.0, "ic95_inferior": 0.0, "ic95_superior": 0.0,
            "t": 0.0, "p_valor_t": 1.0, "wilcoxon": 0.0,
            "p_valor_wilcoxon": 1.0, "d_cohen": 0.0}])
    t_stat, p_t = stats.ttest_rel(a[:n], b[:n]) if n > 1 else (np.nan, np.nan)
    try:
        w_stat, p_w = stats.wilcoxon(dif) if n > 5 else (np.nan, np.nan)
    except ValueError:
        w_stat, p_w = np.nan, np.nan

    rng = np.random.default_rng(semilla)
    medias = [rng.choice(dif, size=n, replace=True).mean() for _ in range(n_bootstrap)]
    ic_inf, ic_sup = np.percentile(medias, [2.5, 97.5])

    d_cohen = float(dif.mean() / dif.std(ddof=1)) if dif.std(ddof=1) > 0 else np.nan
    return pd.DataFrame([{
        "comparacion": f"{etiqueta_a} - {etiqueta_b}",
        "n_semanas": n,
        "diferencia_media": round(float(dif.mean()), 2),
        "ic95_inferior": round(float(ic_inf), 2),
        "ic95_superior": round(float(ic_sup), 2),
        "t": round(float(t_stat), 3),
        "p_valor_t": round(float(p_t), 4),
        "wilcoxon": round(float(w_stat), 2),
        "p_valor_wilcoxon": round(float(p_w), 4),
        "d_cohen": round(float(d_cohen), 3),
    }])


def bootstrap_media(valores, n=5000, semilla=42):
    rng = np.random.default_rng(semilla)
    valores = np.asarray(valores, dtype=float)
    medias = [rng.choice(valores, size=valores.size, replace=True).mean() for _ in range(n)]
    return float(np.percentile(medias, 2.5)), float(np.percentile(medias, 97.5))
