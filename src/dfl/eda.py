"""Utilidades de EDA: tablas reproducibles, figuras y diagnósticos.

Todas las tablas se guardan en `outputs/tablas` y todas las figuras en
`outputs/figuras` con el número que tendrán en el capítulo 6, de modo que el
documento y el código no se desalineen.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config

try:  # matplotlib es opcional para los módulos de cálculo (CI sin gráficos)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
except ImportError:  # pragma: no cover
    plt = None


def _requiere_plt() -> None:
    if plt is None:
        raise RuntimeError(
            "matplotlib no está instalado en este entorno. "
            "Instala las dependencias con: pip install -r requirements.txt")


# --------------------------------------------------------------------------
# Estilo
# --------------------------------------------------------------------------
def aplicar_estilo() -> None:
    _requiere_plt()
    plt.rcParams.update({
        "figure.dpi": 110,
        "savefig.dpi": config.DPI,
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "DejaVu Sans"],
        "font.size": 9,
        "axes.titlesize": 10,
        "axes.titleweight": "bold",
        "axes.labelsize": 9,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "grid.linestyle": "--",
        "legend.frameon": False,
        "figure.autolayout": True,
    })


# --------------------------------------------------------------------------
# Salidas
# --------------------------------------------------------------------------
def guardar_tabla(df: pd.DataFrame, nombre: str, index: bool = False,
                  decimales: int = 2) -> None:
    """Guarda la tabla en CSV y en XLSX (para pegarla en Word sin reescribirla)."""
    out = df.copy()
    num = out.select_dtypes(include=[np.number]).columns
    out[num] = out[num].round(decimales)
    csv = config.OUT_TABLAS / f"{nombre}.csv"
    xlsx = config.OUT_TABLAS / f"{nombre}.xlsx"
    out.to_csv(csv, index=index, encoding="utf-8-sig")
    with pd.ExcelWriter(xlsx) as writer:
        out.to_excel(writer, sheet_name=nombre[:31], index=index)


def guardar_figura(fig, nombre: str, dpi: int | None = None) -> None:
    fig.savefig(config.OUT_FIGURAS / f"{nombre}.png",
                dpi=dpi or config.DPI, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# --------------------------------------------------------------------------
# Tablas descriptivas
# --------------------------------------------------------------------------
def descriptivos(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """Estadísticos descriptivos con dispersión, forma y valores extremos."""
    filas = []
    for c in cols:
        s = pd.to_numeric(df[c], errors="coerce").dropna()
        if s.empty:
            continue
        q1, q3 = s.quantile(0.25), s.quantile(0.75)
        iqr = q3 - q1
        outliers = int(((s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)).sum())
        filas.append({
            "variable": c,
            "etiqueta": config.ETIQUETAS_VARS.get(c, c),
            "n": int(s.size),
            "media": s.mean(),
            "desv_est": s.std(),
            "cv": s.std() / s.mean() if s.mean() else np.nan,
            "min": s.min(),
            "p25": q1,
            "mediana": s.median(),
            "p75": q3,
            "max": s.max(),
            "asimetria": s.skew(),
            "curtosis": s.kurt(),
            "n_ceros": int((s == 0).sum()),
            "n_outliers_iqr": outliers,
        })
    return pd.DataFrame(filas)


def perfil_clases(panel: pd.DataFrame) -> pd.DataFrame:
    """Conteo y porcentaje de instancias por clase (requisito del OE1)."""
    col = config.ETIQUETA
    tabla = (panel[col].value_counts(dropna=False)
             .rename_axis("clase")
             .reset_index(name="instancias"))
    tabla["porcentaje"] = (tabla["instancias"] / len(panel) * 100).round(2)
    return tabla


def tabla_frecuencias(df: pd.DataFrame, col: str, top: int = 15) -> pd.DataFrame:
    """Frecuencias absolutas y relativas de una categórica."""
    t = (df[col].fillna("SIN DATO").value_counts()
         .head(top).rename_axis(col).reset_index(name="frecuencia"))
    t["pct"] = (t["frecuencia"] / len(df) * 100).round(2)
    return t


# --------------------------------------------------------------------------
# Correlación y multicolinealidad
# --------------------------------------------------------------------------
def matriz_correlacion(df: pd.DataFrame, cols: list[str],
                       metodo: str = "spearman") -> pd.DataFrame:
    return df[cols].astype(float).corr(method=metodo)


def pares_correlacionados(corr: pd.DataFrame, umbral: float = 0.8) -> pd.DataFrame:
    """Pares de predictores con |r| por encima del umbral (riesgo de colinealidad)."""
    pares = []
    cols = list(corr.columns)
    for i, a in enumerate(cols):
        for b in cols[i + 1:]:
            r = corr.loc[a, b]
            if pd.notna(r) and abs(r) >= umbral:
                pares.append({"var_1": a, "var_2": b, "r": round(float(r), 3)})
    return pd.DataFrame(pares).sort_values("r", key=abs, ascending=False).reset_index(drop=True)


def vif(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """Factor de inflación de varianza a partir de la matriz de correlación.

    VIF_j = 1 / (1 - R2_j); con la matriz R, VIF = diag(R^-1). Se usa la
    pseudoinversa para tolerar colinealidad perfecta.
    """
    x = df[cols].astype(float).dropna()
    r = x.corr().to_numpy()
    inv = np.linalg.pinv(r)
    valores = np.diag(inv)
    tabla = pd.DataFrame({"variable": cols, "vif": valores})
    tabla["vif"] = tabla["vif"].round(2)
    tabla["lectura"] = np.select(
        [tabla["vif"] >= 10, tabla["vif"] >= 5],
        ["colinealidad alta", "colinealidad moderada"],
        default="aceptable")
    return tabla.sort_values("vif", ascending=False).reset_index(drop=True)


# --------------------------------------------------------------------------
# Figuras reutilizables
# --------------------------------------------------------------------------
def histograma(df: pd.DataFrame, col: str, bins: int = 30, titulo: str | None = None):
    _requiere_plt()
    fig, ax = plt.subplots(figsize=config.FIG_SIZE)
    ax.hist(pd.to_numeric(df[col], errors="coerce").dropna(), bins=bins,
            color=config.PALETA["secundario"], edgecolor="white")
    ax.set_title(titulo or config.ETIQUETAS_VARS.get(col, col))
    ax.set_xlabel(config.ETIQUETAS_VARS.get(col, col))
    ax.set_ylabel("Frecuencia")
    return fig


def caja(df: pd.DataFrame, col: str, por: str | None = None, titulo: str | None = None):
    _requiere_plt()
    fig, ax = plt.subplots(figsize=config.FIG_SIZE)
    if por is None:
        ax.boxplot(pd.to_numeric(df[col], errors="coerce").dropna(), vert=False)
        ax.set_xlabel(config.ETIQUETAS_VARS.get(col, col))
    else:
        grupos = [g[col].astype(float).dropna().to_numpy()
                  for _, g in df.groupby(por, observed=True)]
        etiquetas = [str(k) for k, _ in df.groupby(por, observed=True)]
        ax.boxplot(grupos, labels=etiquetas, vert=True)
        ax.set_ylabel(config.ETIQUETAS_VARS.get(col, col))
        ax.set_xlabel(por)
    ax.set_title(titulo or f"Distribución de {config.ETIQUETAS_VARS.get(col, col)}")
    return fig


def heatmap_correlacion(corr: pd.DataFrame, titulo: str | None = None):
    _requiere_plt()
    fig, ax = plt.subplots(figsize=(9.5, 8))
    im = ax.imshow(corr.to_numpy(), cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(range(len(corr)), corr.columns, rotation=90, fontsize=7)
    ax.set_yticks(range(len(corr)), corr.columns, fontsize=7)
    ax.set_title(titulo or "Matriz de correlación de Spearman")
    ax.grid(False)
    fig.colorbar(im, ax=ax, shrink=0.75, label="r de Spearman")
    return fig


def serie_temporal(df: pd.DataFrame, x: str, y: list[str], titulo: str | None = None):
    _requiere_plt()
    import matplotlib.ticker as mticker
    fig, ax = plt.subplots(figsize=(10, 4.5))
    for i, col in enumerate(y):
        ax.plot(pd.to_datetime(df[x]), df[col].astype(float),
                label=config.ETIQUETAS_VARS.get(col, col), linewidth=1.3,
                color=list(config.PALETA.values())[i % len(config.PALETA)])
    ax.set_title(titulo or "Serie semanal")
    ax.set_xlabel("Semana")
    ax.set_ylabel("Soles (S/)")
    ax.yaxis.set_major_formatter(
        mticker.FuncFormatter(lambda v, _: f"{v:,.0f}".replace(",", " ")))
    ax.legend(ncol=2, fontsize=8)
    return fig


def barras_clase(tabla: pd.DataFrame, col_clase: str = "clase",
                 col_valor: str = "instancias", titulo: str | None = None):
    _requiere_plt()
    fig, ax = plt.subplots(figsize=(6.5, 4))
    colores = [config.COLORES_CLASE.get(k, config.PALETA["neutro"])
               for k in tabla[col_clase]]
    ax.bar(tabla[col_clase].astype(str), tabla[col_valor], color=colores)
    for i, v in enumerate(tabla[col_valor]):
        ax.text(i, v, f"{int(v)}", ha="center", va="bottom", fontsize=9)
    ax.set_title(titulo or "Instancias por clase")
    ax.set_ylabel("Semanas")
    return fig
