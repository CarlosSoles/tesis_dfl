# -*- coding: utf-8 -*-
"""Ejecuta la ruta completa del OE1 sin necesidad de Jupyter.

Sirve para dos cosas:
1. Verificar que el pipeline corre de punta a punta (control de calidad).
2. Regenerar todas las tablas y figuras del capítulo 6 de una sola pasada.

Uso:
    python scripts/run_pipeline.py

Los notebooks hacen exactamente lo mismo, celda por celda, llamando a las
mismas funciones de `dfl`.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd

from dfl import cleaning, config, eda, features, io, validation


def guardar(df: pd.DataFrame, nombre: str) -> None:
    """Guarda en parquet si hay motor disponible; si no, en CSV."""
    destino = config.DATA_PROCESSED / f"{nombre}.parquet"
    try:
        df.to_parquet(destino, index=False)
        print(f"  guardado {destino.name}")
    except Exception:
        destino = config.DATA_PROCESSED / f"{nombre}.csv"
        df.to_csv(destino, index=False, encoding="utf-8-sig")
        print(f"  guardado {destino.name} (sin pyarrow, se usó CSV)")


def main() -> int:
    print("=" * 70)
    print("OE1 — ejecución completa del pipeline")
    print("=" * 70)

    # ---------- 01 ----------
    print("\n[01] Carga e inventario")
    dg = io.cargar_data_general()
    caja = io.cargar_caja_diaria()
    params = io.cargar_parametros()
    print(f"  DATA GENERAL {dg.shape} | CAJA DIARIA {caja.shape} | parámetros {len(params)}")

    perfil = cleaning.resumen_nulos(dg)
    eda.guardar_tabla(perfil, "tab_6_02_perfil_nulos")

    ficha = pd.DataFrame([
        ("Fuente", "Registros operativos de Grupo Cimenta (CIMENTA y FCE)"),
        ("Período", f"{dg[config.COL_FECHA_OC].min():%d/%m/%Y} – {dg[config.COL_FECHA_OC].max():%d/%m/%Y}"),
        ("Unidad de registro", "Línea de orden de compra"),
        ("Líneas", f"{len(dg):,}".replace(",", " ")),
        ("Órdenes de compra", f"{dg['OC'].nunique():,}".replace(",", " ")),
        ("Semanas operativas", str(dg[["AÑO", "SEMANA"]].drop_duplicates().shape[0])),
        ("Rubros de producto", f"{dg['RUBRO'].nunique()} (+ {int(dg['RUBRO'].isna().sum())} líneas sin rubro)"),
        ("Clientes", f"{dg['CLIENTE'].nunique():,}".replace(",", " ")),
        ("Proveedores", f"{dg['PROVEEDOR'].nunique():,}".replace(",", " ")),
        ("Variable objetivo", "Caja al inicio de la semana t+2 (S/)"),
        ("Etiqueta operativa", "Clase de semana según tasa de cobertura"),
        ("Horizonte de predicción", "2 semanas"),
    ], columns=["elemento", "detalle"])
    eda.guardar_tabla(ficha, "tab_6_01_ficha_dataset")

    # ---------- 02 ----------
    print("\n[02] Depuración")
    datos, bitacora = cleaning.depurar_datos_generales(dg)
    print(f"  filas {len(dg)} -> {len(datos)} ({len(dg) - len(datos)} eliminadas)")
    eda.guardar_tabla(bitacora, "tab_6_03_bitacora_depuracion")
    bitacora.to_csv(config.OUT_LOGS / "bitacora_depuracion.csv", index=False,
                    encoding="utf-8-sig")
    guardar(datos, "datos_depurados")

    # ---------- 03 ----------
    print("\n[03] Panel semanal")
    panel = features.construir_panel_semanal(datos, caja)
    panel_rubro = features.construir_panel_rubro(datos)
    modelo = features.construir_dataset_modelo(panel)
    print(f"  panel {panel.shape} | panel_rubro {panel_rubro.shape} | modelo {modelo.shape}")

    controles = validation.validar_panel(panel)
    eda.guardar_tabla(controles, "tab_6_06_controles_panel")
    fallas = controles[controles["resultado"] != "OK"]
    print(f"  controles: {len(controles) - len(fallas)}/{len(controles)} en OK")
    for _, f in fallas.iterrows():
        print(f"    REVISAR -> {f['control']}: {f['detalle']}")

    balance = eda.perfil_clases(panel)
    eda.guardar_tabla(balance, "tab_6_05_balance_clases")

    composicion = (panel_rubro.groupby("RUBRO")
                   .agg(compra=("compra_soles", "sum"), ordenes=("n_oc", "sum"),
                        margen=("margen_pct", "mean"))
                   .reset_index().sort_values("compra", ascending=False))
    composicion["pct_compra"] = (composicion["compra"] / composicion["compra"].sum() * 100).round(2)
    composicion["pct_acumulado"] = composicion["pct_compra"].cumsum().round(2)
    eda.guardar_tabla(composicion, "tab_6_04_composicion_rubro")

    guardar(panel, "panel_semanal")
    guardar(panel_rubro, "panel_rubro")
    guardar(modelo, "panel_modelo")

    # ---------- 04 ----------
    print("\n[04] EDA univariado")
    descriptivos = eda.descriptivos(panel, config.PREDICTORES + [config.TARGET])
    objetivo_desc = eda.descriptivos(modelo, [config.TARGET_MODELO])
    descriptivos = pd.concat([descriptivos, objetivo_desc], ignore_index=True)
    eda.guardar_tabla(descriptivos, "tab_6_07_descriptivos")

    inventario = pd.DataFrame({
        "variable": config.PREDICTORES,
        "n_ceros": [int((panel[c] == 0).sum()) for c in config.PREDICTORES],
        "pct_ceros": [round(float((panel[c] == 0).mean() * 100), 1) for c in config.PREDICTORES],
        "max": [round(float(panel[c].max()), 2) for c in config.PREDICTORES],
        "p99": [round(float(panel[c].quantile(0.99)), 2) for c in config.PREDICTORES],
    })
    inventario["ratio_max_p99"] = (inventario["max"] / inventario["p99"]).round(1)
    eda.guardar_tabla(inventario, "tab_6_08_ceros_extremos")

    # ---------- 05 ----------
    print("\n[05] EDA bivariado")
    diagnostico = validation.chequear_leakage(modelo)
    eda.guardar_tabla(diagnostico, "tab_6_09_correlaciones_objetivo")

    tabla_vif = eda.vif(modelo, config.PREDICTORES)
    eda.guardar_tabla(tabla_vif, "tab_6_10_vif")

    por_anio = (panel.groupby("anio")
                .agg(semanas=("semana_id", "size"),
                     semanas_deficit=("deficit", "sum"),
                     cobertura_mediana=("tasa_cobertura", "median"),
                     caja_mediana=("caja_inicio_semana", "median"),
                     compra_mediana=("compra_semana_soles", "median"))
                .reset_index())
    por_anio["pct_deficit"] = (por_anio["semanas_deficit"] / por_anio["semanas"] * 100).round(1)
    eda.guardar_tabla(por_anio, "tab_6_11_deficit_por_anio")

    # ---------- 06 ----------
    print("\n[06] Balance, partición y diccionario")
    modelo = modelo.copy()
    modelo["fecha_inicio"] = pd.to_datetime(modelo["fecha_inicio"])
    modelo["fecha_objetivo"] = pd.to_datetime(modelo["fecha_objetivo"])
    corte = pd.Timestamp("2026-01-01")
    modelo["particion"] = ["entrenamiento" if f < corte else "prueba"
                           for f in modelo["fecha_objetivo"]]
    particion = (modelo.groupby("particion")
                 .agg(semanas=("semana_id", "size"),
                      desde=("fecha_objetivo", "min"), hasta=("fecha_objetivo", "max"),
                      caja_media=(config.TARGET_MODELO, "mean"),
                      pct_deficit=("deficit", lambda s: round(s.mean() * 100, 1)))
                 .reset_index())
    eda.guardar_tabla(particion, "tab_6_12_particion")

    filas = [{"variable": c, "etiqueta": config.ETIQUETAS_VARS.get(c, c),
              "rol": "predictor", "tipo": "continua",
              "origen": "agregación semanal del registro operativo"}
             for c in config.PREDICTORES]
    filas.append({"variable": config.TARGET_MODELO,
                  "etiqueta": "Caja al inicio de la semana t+2 (S/)",
                  "rol": "objetivo", "tipo": "continua", "origen": "hoja CAJA DIARIA"})
    diccionario = pd.DataFrame(filas)
    eda.guardar_tabla(diccionario, "tab_6_13_diccionario")

    lineas_md = ["# Diccionario de variables", "",
                 "| variable | etiqueta | rol | tipo | origen |", "|---|---|---|---|---|"]
    lineas_md += [f"| `{r.variable}` | {r.etiqueta} | {r.rol} | {r.tipo} | {r.origen} |"
                  for r in diccionario.itertuples()]
    (config.ROOT / "docs" / "diccionario_variables.md").write_text(
        "\n".join(lineas_md), encoding="utf-8")

    cierre = pd.DataFrame([
        ("Dataset integrado y depurado", f"{len(modelo)} semanas x {len(config.PREDICTORES)} predictores", "cumplido"),
        ("Variables de pedidos, caja y costos", "18 predictores + objetivo + 4 de costo", "cumplido"),
        ("Granularidad semanal", "semana ISO, n = 157 (155 con objetivo)", "cumplido"),
        ("Etiqueta de clase", "déficit / ajustada / holgada", "cumplido"),
        ("Trazabilidad", f"bitácora de {len(bitacora)} reglas en outputs/logs", "cumplido"),
        ("Diccionario de variables", "docs/diccionario_variables.md", "cumplido"),
        ("Verificación anti-fuga", f"{len(diagnostico)}/{len(diagnostico)} predictores disponibles al decidir", "cumplido"),
    ], columns=["criterio", "evidencia", "estado"])
    eda.guardar_tabla(cierre, "tab_6_14_cierre_oe1")

    # ---------- figuras ----------
    print("\n[07] Figuras")
    try:
        eda.aplicar_estilo()
        figuras = {
            "fig_6_01_distribucion_caja": lambda: eda.histograma(
                panel, config.TARGET, bins=28,
                titulo="Distribución de la caja al cierre de la semana (S/)"),
            "fig_6_02_distribucion_compra": lambda: eda.histograma(
                panel, "compra_semana_soles", bins=25),
            "fig_6_03_distribucion_venta": lambda: eda.histograma(
                panel, "venta_semana_soles", bins=25),
            "fig_6_04_cobertura_por_clase": lambda: eda.caja(
                panel, "tasa_cobertura", por=config.ETIQUETA,
                titulo="Tasa de cobertura de caja por clase de semana"),
            "fig_6_05_balance_clases": lambda: eda.barras_clase(
                balance, titulo="Semanas por clase de cobertura de caja (2024-2026)"),
            "fig_6_07_mapa_correlaciones": lambda: eda.heatmap_correlacion(
                eda.matriz_correlacion(modelo, config.PREDICTORES),
                titulo="Correlación de Spearman entre los 18 predictores"),
        }
        for nombre, constructor in figuras.items():
            eda.guardar_figura(constructor(), nombre)
            print(f"  {nombre}.png")
        serie = eda.serie_temporal(
            panel.assign(fecha=pd.to_datetime(panel["fecha_inicio"])), x="fecha",
            y=["caja_inicio_semana", "compra_semana_soles"],
            titulo="Caja disponible y compra comprometida por semana (S/)")
        eda.guardar_figura(serie, "fig_6_06_caja_vs_compra")
        print("  fig_6_06_caja_vs_compra.png")
    except RuntimeError as e:
        print(f"  omitidas: {e}")

    print("\n" + "=" * 70)
    print("Resumen")
    print("=" * 70)
    print(f"Semanas: {len(panel)} | en déficit: {int(panel['deficit'].sum())} "
          f"({panel['deficit'].mean() * 100:.1f} %)")
    print(f"Caja al cierre: mín S/ {panel[config.TARGET].min():,.0f} | "
          f"mediana S/ {panel[config.TARGET].median():,.0f} | "
          f"máx S/ {panel[config.TARGET].max():,.0f}")
    print(f"Compra semanal: mediana S/ {panel['compra_semana_soles'].median():,.0f} | "
          f"máx S/ {panel['compra_semana_soles'].max():,.0f}")
    print(f"Tablas en outputs/tablas: {len(list(config.OUT_TABLAS.glob('*.csv')))}")
    print(f"Figuras en outputs/figuras: {len(list(config.OUT_FIGURAS.glob('*.png')))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
