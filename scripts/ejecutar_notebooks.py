# -*- coding: utf-8 -*-
"""Ejecuta los notebooks del OE1 celda por celda, sin Jupyter.

Sirve como control de calidad: si un notebook se rompe, este script lo dice con
el notebook, la celda y el error. Uso:

    python scripts/ejecutar_notebooks.py
"""
from __future__ import annotations

import json
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NB_DIR = ROOT / "notebooks"
sys.path.insert(0, str(ROOT / "src"))

ORDEN = [
    "01_carga_y_diagnostico.ipynb",
    "02_limpieza_y_reglas.ipynb",
    "03_panel_semanal.ipynb",
    "04_eda_univariado.ipynb",
    "05_eda_bivariado.ipynb",
    "06_balance_particion.ipynb",
]


def ejecutar(ruta: Path) -> tuple[int, int]:
    nb = json.loads(ruta.read_text(encoding="utf-8"))
    globs: dict = {"__name__": "__main__"}
    ejecutadas = 0
    for i, celda in enumerate(nb["cells"]):
        if celda["cell_type"] != "code":
            continue
        codigo = celda["source"]
        if isinstance(codigo, list):
            codigo = "".join(codigo)
        try:
            exec(compile(codigo, f"{ruta.name}:celda {i}", "exec"), globs)
            ejecutadas += 1
        except Exception:
            print(f"\n[FALLO] {ruta.name} — celda {i}")
            print("-" * 60)
            print(codigo[:600])
            print("-" * 60)
            traceback.print_exc()
            raise
    return ejecutadas, len(nb["cells"])


def main() -> int:
    fallos = 0
    for nombre in ORDEN:
        ruta = NB_DIR / nombre
        print(f"\n>>> {nombre}")
        try:
            ok, total = ejecutar(ruta)
            print(f"    OK: {ok} celdas de código ejecutadas (de {total} celdas)")
        except Exception:
            fallos += 1
            print(f"    ERROR en {nombre}")
            break
    print("\n" + "=" * 60)
    print("Resultado:", "todos los notebooks ejecutan" if fallos == 0
          else f"{fallos} notebook(s) con error")
    return 0 if fallos == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
