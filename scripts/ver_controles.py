# -*- coding: utf-8 -*-
"""Muestra la tabla de controles del panel (evidencia de la Figura 3).

Uso:
    python scripts/ver_controles.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from dfl import config, features, io, validation

datos = io.cargar_plano(config.DATA_INTERIM / "datos_depurados")
caja = io.cargar_caja_diaria()
panel = features.construir_panel_semanal(datos, caja)
controles = validation.validar_panel(panel)

print("VERIFICACIÓN DE INTEGRIDAD DEL PANEL SEMANAL")
print("Dataset: Grupo Cimenta 2024-2026 | n =", len(panel), "semanas")
print("=" * 86)
print(controles.to_string(index=False, max_colwidth=120))
print("=" * 86)
ok = int((controles["resultado"] == "OK").sum())
print(f"Resultado: {ok} de {len(controles)} controles conformes")
