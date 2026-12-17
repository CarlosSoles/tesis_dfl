# -*- coding: utf-8 -*-
"""Diagrama del pipeline: texto garantizado, sin partir palabras, medido en puntos.

1 unidad horizontal = 11,52 pt; 1 unidad vertical = 6,48 pt (figura 16 x 9 in).
"""
from __future__ import annotations

import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Ellipse, FancyArrowPatch, FancyBboxPatch, Rectangle

OUT = Path(r"C:\Users\Carlos Ahumada Soles\OneDrive\Documentos\tesis\salvemos la tesis\ejecucicon_tesis\tesis_dfl\outputs\figuras")
NAVY, MID, WINE, GRAY, GREEN, DARK = "#1F3864", "#2E75B6", "#C00000", "#7F7F7F", "#548235", "#262626"
W_IN, H_IN = 16.0, 9.0
PT_X, PT_Y = W_IN * 72 / 100, H_IN * 72 / 100

plt.rcParams.update({"font.family": "DejaVu Sans", "svg.fonttype": "none"})
fig, ax = plt.subplots(figsize=(W_IN, H_IN))
ax.set_xlim(0, 100)
ax.set_ylim(0, 100)
ax.axis("off")
fig.canvas.draw()
RENDER = fig.canvas.get_renderer()


def escribir(x, y, w, h, texto, *, fs, bold=False, color=DARK, pad=0.5, max_lineas=7):
    tam = fs
    lineas = [""]
    while tam >= 5.0:
        chars = max(8, int((w - 2 * pad) * PT_X / (0.54 * tam)))
        lineas = []
        for par in str(texto).split("\n"):
            lineas += textwrap.wrap(par, chars, break_long_words=False,
                                    break_on_hyphens=False) or [""]
        if len(lineas) <= max_lineas:
            t = ax.text(x + w / 2, y + h / 2, "\n".join(lineas), ha="center", va="center",
                        fontsize=tam, color=color, fontweight="bold" if bold else "normal",
                        linespacing=1.3, zorder=3)
            bb = t.get_window_extent(renderer=RENDER)
            inv = ax.transData.inverted()
            (x0, y0), (x1, y1) = inv.transform([[bb.x0, bb.y0], [bb.x1, bb.y1]])
            if (x1 - x0) <= w - 0.3 and (y1 - y0) <= h - 0.6:
                return
            t.remove()
        tam -= 0.3
    ax.text(x + w / 2, y + h / 2, "\n".join(lineas), ha="center", va="center",
            fontsize=max(tam, 5.0), color=color, fontweight="bold" if bold else "normal",
            linespacing=1.25, zorder=3)


def caja(x, y, w, h, texto, *, borde, relleno="white", color=DARK, fs=9.6,
         bold=False, lw=1.6, radio=0.9):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={radio}",
                                linewidth=lw, edgecolor=borde, facecolor=relleno, zorder=2))
    escribir(x, y, w, h, texto, fs=fs, bold=bold, color=color)


def cabecera(x, y, w, h, texto, color, fs=9.8):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.9",
                                linewidth=0, facecolor=color, zorder=2))
    escribir(x, y, w, h, texto, fs=fs, bold=True, color="white", pad=0.4, max_lineas=3)


def numero(x, y, n):
    ax.add_patch(Circle((x, y), 1.2, facecolor=GRAY, edgecolor="white", linewidth=1.5, zorder=5))
    ax.text(x, y, str(n), ha="center", va="center", fontsize=10.5, color="white",
            fontweight="bold", zorder=6)


def flecha(x0, y0, x1, y1, color=NAVY, rad=0.0, lw=2.6):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=17,
                                 linewidth=lw, color=color, zorder=4,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=1, shrinkB=1))


# ---------------- título ----------------
ax.text(50, 95.0, "Arquitectura y flujo del sistema basado", ha="center", va="center",
        fontsize=20, fontweight="bold", color=NAVY)
ax.text(50, 90.3, "en Decision Focused Learning: del registro operativo a la salida de resultados",
        ha="center", va="center", fontsize=20, fontweight="bold", color=NAVY)

# ---------------- geometría ----------------
W = 12.0
X1, X2, X3, X4, X5, X6 = 1.8, 15.6, 41.0, 55.4, 69.8, 84.2
DS_X, DS_W = 29.2, 7.6
Y_HDR, H_HDR = 79.0, 7.2

# columna 1
cabecera(X1, Y_HDR, W, H_HDR, "Registros operativos de\nGrupo Cimenta\n(2024–2026)", NAVY, fs=8.8)
numero(X1 + W - 1.3, Y_HDR + H_HDR + 1.3, 1)
caja(X1 + 0.25, 60.0, W - 0.5, 12.0, "Pedidos confirmados\n(3 382 OC)", borde=NAVY)
caja(X1 + 0.25, 46.0, W - 0.5, 12.0, "Caja diaria: saldo,\nCxC y CxP", borde=NAVY)
caja(X1 + 0.25, 30.0, W - 0.5, 14.0,
     "Parámetros: factoring\n1,8 % mensual ·\npenalidad 0,25 % diaria", borde=NAVY, fs=9.2)

# columna 2
cabecera(X2, Y_HDR, W, H_HDR, "Pipeline analítico\n(CRISP-DM)", MID, fs=9.4)
numero(X2 + W - 1.3, Y_HDR + H_HDR + 1.3, 2)
for yy, it in zip([65.5, 54.0, 42.5, 31.0],
                  ["Ingesta y validación", "Depuración e imputación (9 reglas)",
                   "Agregación semanal (157 semanas)", "18 predictores + objetivo + etiqueta de clase"]):
    caja(X2 + 0.25, yy, W - 0.5, 8.5, it, borde=MID, fs=9.4)

# dataset
cx = DS_X + DS_W / 2
ax.add_patch(Rectangle((cx - 2.3, 57.5), 4.6, 5.5, facecolor=NAVY, edgecolor="none", zorder=2))
ax.add_patch(Ellipse((cx, 63.0), 4.6, 1.7, facecolor=NAVY, edgecolor="none", zorder=3))
ax.add_patch(Ellipse((cx, 57.5), 4.6, 1.7, facecolor=NAVY, edgecolor="none", zorder=2))
for yy in (60.1, 62.0):
    ax.plot([cx - 2.3, cx + 2.3], [yy, yy], color="white", linewidth=1.0, zorder=4)
ax.text(cx, 52.0, "Dataset\nintegrado", ha="center", va="center", fontsize=9.6,
        fontweight="bold", color=DARK, linespacing=1.3)
ax.text(cx, 46.6, "157 semanas ×\n18 variables", ha="center", va="center", fontsize=8.4,
        color=DARK, linespacing=1.3)

# columna 3
cabecera(X3, Y_HDR, W, H_HDR, "Predictor de\ncaja (inicio t+2)", MID, fs=9.2)
numero(X3 + W - 1.3, Y_HDR + H_HDR + 1.3, 3)
caja(X3 + 0.25, 50.5, W - 0.5, 22.5,
     "Regresión ridge · 18 variables (16 efectivas) · línea base: error cuadrático",
     borde=MID, fs=9.4)
caja(X3 + 0.25, 30.0, W - 0.5, 17.0,
     "DFL-calibración\n(costo total de la decisión)", borde=WINE, fs=9.4, lw=2.3)
ax.add_patch(FancyBboxPatch((X3 + 3.5, 47.0), 5.0, 2.2, boxstyle="round,pad=0,rounding_size=0.55",
                            facecolor=WINE, edgecolor="none", zorder=5))
ax.text(X3 + 6.0, 48.1, "propuesta", ha="center", va="center", fontsize=8.0,
        color="white", fontweight="bold", zorder=6)

# columna 4
cabecera(X4, Y_HDR, W, H_HDR, "Modelo de\nasignación semanal", WINE, fs=9.2)
numero(X4 + W - 1.3, Y_HDR + H_HDR + 1.3, 4)
caja(X4 + 0.25, 58.0, W - 0.5, 14.0, "Mochila 0-1:\nmaximizar margen", borde=WINE, fs=9.6)
caja(X4 + 0.25, 41.5, W - 0.5, 13.5, "Restricción:\ncompra ≤ caja proyectada", borde=WINE, fs=9.6)
caja(X4 + 0.25, 30.0, W - 0.5, 9.0, "Salida: comprar ·\nfinanciar · postergar",
     borde=WINE, relleno=WINE, color="white", bold=True, fs=9.0)

# columna 5
cabecera(X5, Y_HDR, W, H_HDR, "Plataforma web\nen tres capas", NAVY, fs=9.2)
numero(X5 + W - 1.3, Y_HDR + H_HDR + 1.3, 5)
for yy, it in zip([65.5, 54.0, 42.5],
                  ["Presentación:\nReact + Tailwind", "Lógica: Python +\nFastAPI",
                   "Datos: PostgreSQL"]):
    caja(X5 + 0.25, yy, W - 0.5, 8.5, it, borde=NAVY, fs=9.2)
caja(X5 + 0.25, 30.0, W - 0.5, 9.0, "Comprador aprueba\no ajusta\n(human-in-the-loop)",
     borde=NAVY, fs=8.8, lw=2.0)

# columna 6
cabecera(X6, Y_HDR, W, H_HDR, "Resultados y\nvisualización", MID, fs=9.4)
numero(X6 + W - 1.3, Y_HDR + H_HDR + 1.3, 6)
for yy, it in zip([65.5, 54.0, 42.5, 31.0],
                  ["Panel semanal recomendado", "Caja proyectada frente a caja real",
                   "Costo total comparado entre políticas", "Tablas y figuras del informe"]):
    caja(X6 + 0.25, yy, W - 0.5, 8.5, it, borde=MID, fs=9.0)

# ---------------- flechas ----------------
Y = 58.0
flecha(X1 + W, Y, X2, Y)
flecha(X2 + W, Y, DS_X - 0.3, Y)
flecha(DS_X + DS_W, Y, X3, Y)
flecha(X3 + W, Y, X4, Y)
flecha(X4 + W, Y, X5, Y)
flecha(X5 + W, 34.5, X6, 34.5)

# ---------------- banda de evaluación ----------------
BX, BW, BY, BH = 36.0, 52.0, 4.5, 10.0
ax.add_patch(FancyBboxPatch((BX, BY), BW, BH, boxstyle="round,pad=0,rounding_size=1.0",
                            facecolor=GREEN, edgecolor="none", zorder=2))
ax.text(BX + BW / 2, BY + BH / 2,
        "Evaluación comparativa: práctica actual · predecir-y-optimizar\n"
        "Decision Focused Learning · 52 semanas de prueba, contraste pareado",
        ha="center", va="center", fontsize=10.0, color="white", fontweight="bold",
        zorder=3, linespacing=1.5)

flecha(X4 + W / 2, 30.0, X4 + W / 2, BY + BH + 0.3, color=GREEN)
flecha(BX + 1.5, BY + BH, X3 + 1.5, 30.0, color=GREEN, rad=-0.35)
ax.text(X3 + 3.2, 22.0, "reentrenamiento periódico", ha="left", va="center",
        fontsize=9.4, color=DARK)

fig.savefig(OUT / "fig_6_01_pipeline.png", dpi=300, bbox_inches="tight",
            facecolor="white", pad_inches=0.15)
fig.savefig(OUT / "fig_6_01_pipeline.svg", bbox_inches="tight",
            facecolor="white", pad_inches=0.15)
print("Guardado PNG y SVG")
