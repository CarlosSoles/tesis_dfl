# -*- coding: utf-8 -*-
"""Exporta el modelo DFL-calibración de OE2 a un artefacto JSON para la API.

El artefacto contiene el escalador, los coeficientes de la regresión ridge,
el sesgo de calibración y los metadatos necesarios para auditarlo.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import numpy as np
import pandas as pd

from dfl import config, io, models
import run_oe2

OUTPUT = ROOT / "backend" / "models" / "caja_dfl_v1.json"


def main() -> None:
    panel = io.cargar_plano(config.DATA_PROCESSED / "panel_modelo")
    datos = io.cargar_plano(config.DATA_INTERIM / "datos_depurados")
    instancias = run_oe2.construir_instancias(panel, datos)

    X = panel[config.PREDICTORES].to_numpy(float)
    y = panel[config.TARGET_MODELO].to_numpy(float)
    fechas = pd.to_datetime(panel["fecha_objetivo"])
    es_train = (fechas < pd.Timestamp("2026-01-01")).to_numpy()
    idx_tr = np.where(es_train)[0]
    idx_test = np.where(~es_train)[0]

    esc = models.Escalador().fit(X[idx_tr])
    Z = esc.transform(X)
    corte = int(len(idx_tr) * 0.8)
    idx_inner, idx_val = idx_tr[:corte], idx_tr[corte:]

    alpha = 100.0
    m_inner = models.RidgeMSE(alpha=alpha).fit(Z[idx_inner], y[idx_inner])
    mse_val = m_inner.predict(Z[idx_val])
    media_val = float(np.mean(mse_val))
    inst_val = [instancias[i] for i in idx_val]
    y_val = y[idx_val]

    best = None
    for rel in np.round(np.arange(-1.0, 1.51, 0.05), 2):
        shift = float(rel) * media_val
        det = run_oe2.evaluar_predicciones(mse_val + shift, inst_val, y_val)
        cost = float(det["costo_total"].sum())
        if best is None or cost < best[0]:
            best = (cost, float(rel), shift)
    validation_cost, relative_shift, delta = best

    m_final = models.RidgeMSE(alpha=alpha).fit(Z[idx_tr], y[idx_tr])
    trained_until = fechas.iloc[idx_tr].max().date().isoformat()

    artifact = {
        "model_id": config.TARGET_MODELO,
        "version": 1,
        "model_type": "ridge_mse_plus_delta",
        "target": config.TARGET_MODELO,
        "target_label": "Caja al inicio de la semana t+2 (S/)",
        "features": list(config.PREDICTORES),
        "scaler_mean": [float(value) for value in esc.media],
        "scaler_std": [float(value) for value in esc.desv],
        "beta": [float(value) for value in m_final.beta],
        "intercept": float(m_final.media_y),
        "alpha": alpha,
        "delta": delta,
        "relative_shift": relative_shift,
        "training_rows": int(len(idx_tr)),
        "test_rows": int(len(idx_test)),
        "trained_until": trained_until,
        "validation_total_cost": validation_cost,
        "source": "panel_modelo.csv",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    canonical = json.dumps(artifact, sort_keys=True, ensure_ascii=False).encode("utf-8")
    artifact["checksum"] = hashlib.sha256(canonical).hexdigest()

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(artifact, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Artefacto escrito en {OUTPUT}")
    print(f"alpha={alpha} delta={delta:,.2f} costo_validación={validation_cost:,.2f}")


if __name__ == "__main__":
    main()
