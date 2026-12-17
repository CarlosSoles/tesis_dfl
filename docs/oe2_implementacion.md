# OE2 — Comparación MSE vs DFL-calibración

## 1. Objetivo

Entrenar y comparar un modelo predictivo de la caja al inicio de la semana planificada bajo dos criterios:

- error cuadrático medio (MSE), que estima la media condicional de la caja;
- DFL-calibración, que ajusta un sesgo aditivo del predictor para minimizar el costo total de la decisión.

La hipótesis de trabajo del OE2 es que el criterio orientado a la decisión reduce el costo total del plan de compras frente al criterio estadístico.

## 2. Datos y partición

- Panel semanal: 157 semanas.
- Dataset de modelado: 155 semanas con objetivo.
- Variable objetivo: caja al inicio de la semana t+2.
- 18 predictores medidos al cierre de la semana t.
- Entrenamiento: 103 semanas.
- Prueba: 52 semanas.
- Validación interna: últimas 21 semanas del entrenamiento (último 20 %).
- Ajuste interno: 82 semanas.

La partición se hizo por la fecha de la semana objetivo, no por la fecha del predictor.

## 3. Esquemas comparados

### 3.1. MSE

Regresión ridge con pérdida cuadrática y penalización L2. El parámetro de regularización se eligió por error cuadrático en la validación interna. El valor seleccionado fue alpha = 100.

### 3.2. DFL-calibración

Parte de la predicción MSE y agrega un sesgo aditivo escalar δ:

- Sea p_i la predicción MSE para la semana i.
- Sea C_total el costo total de la decisión, igual al sobrecosto de financiamiento y atraso más el margen no realizado.
- La calibración elige δ* = argmin_δ Σ C_total(p_i + δ).
- El predictor DFL-calibración es p_i + δ*.

El sesgo se buscó en una grilla de desplazamientos relativos, multiplicando la predicción media de validación por valores entre -1,00 y 1,50 en pasos de 0,05. No se usó la prueba para seleccionar δ.

El valor seleccionado fue:

- desplazamiento relativo: 0,45;
- sesgo aditivo: S/ 136 108,67;
- costo total en validación: S/ 7 630,58.

El costo total permaneció constante desde 0,45 hasta 1,50 porque el plan atendía todos los pedidos de validación. Se eligió el menor desplazamiento del tramo plano.

También se exploraron variantes de gradiente del precio sombra, mínimos cuadrados ponderados y regresión cuantílica. No superaron al MSE y no se usaron en la comparación principal.

## 4. Resultados en las 52 semanas de prueba

### 4.1. Predicción

| Modelo | RMSE (S/) | MAE (S/) | R² | Sesgo (S/) |
|---|---:|---:|---:|---:|
| MSE | 454 413,04 | 326 998,40 | 0,002 | 109 603,66 |
| DFL-calibración | 441 792,67 | 362 299,33 | 0,057 | -26 505,01 |

La calibración redujo el RMSE, elevó el R² y corrigió el sesgo de subestimación del MSE. El MAE aumentó. El resultado muestra que optimizar el costo de la decisión no equivale a optimizar todas las métricas estadísticas.

### 4.2. Decisión

| Modelo | Sobrecosto (S/) | Margen no realizado (S/) | Costo total (S/) | Regret medio (S/) | Atención |
|---|---:|---:|---:|---:|---:|
| MSE | 106 201,95 | 591 935,80 | 698 137,75 | 423,73 | 0,94 |
| DFL-calibración | 96 390,80 | 301 120,79 | 397 511,59 | 235,06 | 0,98 |

La calibración redujo el costo total 43,1 % y el margen no realizado 49,1 %. El sobrecosto estricto bajó 9,2 %. El nivel de atención subió de 94,3 % a 97,8 %.

### 4.3. Contraste pareado por semana

| Comparación | n | Diferencia media | IC 95 % inferior | IC 95 % superior | p (t) | d de Cohen |
|---|---:|---:|---:|---:|---:|---:|
| DFL-calibración - MSE (costo total) | 52 | -5 781,27 | -10 927,40 | -1 761,88 | 0,0171 | -0,342 |
| DFL-calibración - MSE (sobrecosto) | 52 | -188,68 | -444,19 | 11,68 | 0,1138 | -0,223 |
| DFL-calibración - MSE (atención) | 52 | 0,03 | 0,01 | 0,07 | 0,0202 | 0,332 |

La reducción del costo total y el aumento de la atención fueron significativos. La reducción del sobrecosto no alcanzó significancia estadística.

### 4.4. Sensibilidad

Penalidad por atraso:

| Escenario | Penalidad diaria (%) | MSE (S/) | DFL-calibración (S/) | Reducción (%) |
|---|---:|---:|---:|---:|
| alto | 0,50 | 705 580,33 | 402 043,45 | 43,02 |
| bajo | 0,10 | 670 762,34 | 382 643,90 | 42,95 |
| medio | 0,25 | 698 137,75 | 397 511,59 | 43,06 |

Nivel de caja proyectada:

| Caja proyectada (proporción de la real) | MSE (S/) | DFL-calibración (S/) | Reducción (%) |
|---:|---:|---:|---:|
| 0,40 | 1 649 689,10 | 1 134 435,56 | 31,23 |
| 0,60 | 1 102 203,25 | 790 235,57 | 28,30 |
| 0,80 | 847 669,94 | 545 750,12 | 35,62 |
| 0,90 | 763 882,68 | 452 478,67 | 40,77 |
| 1,00 | 698 137,75 | 397 511,59 | 43,06 |
| 1,10 | 621 911,67 | 348 984,90 | 43,89 |
| 1,20 | 547 479,97 | 302 659,87 | 44,72 |
| 1,40 | 445 803,84 | 234 713,50 | 47,35 |
| 1,60 | 367 262,19 | 198 927,15 | 45,84 |
| 2,00 | 253 456,23 | 146 314,14 | 42,27 |

La ventaja de la calibración se mantuvo en los tres escenarios de penalidad y en los diez niveles de caja.

## 5. Interpretación

El MSE subestimó la caja al inicio de t+2. Esa subestimación dejó pedidos sin atender y elevó el margen no realizado. La calibración DFL desplazó las predicciones hacia arriba y redujo el margen perdido. El mayor uso de caja elevó el financiamiento en algunas semanas, pero el ahorro de margen perdido fue mayor.

El sobrecosto estricto mide solo factoring y penalidades. Esa métrica favorece a la política que posterga más pedidos, porque no contabiliza el margen no realizado. Por eso la variable dependiente del estudio es el costo total de la decisión.

La calibración DFL no mejoró todas las métricas estadísticas: redujo el RMSE y el sesgo, pero aumentó el MAE. Eso confirma que el error estadístico y el costo de la decisión no son equivalentes.

## 6. Reproducibilidad

Comandos:

```powershell
.\.venv\Scripts\python.exe scripts\run_pipeline.py
.\.venv\Scripts\python.exe scripts\run_oe2.py
```

Artefactos principales:

- `outputs/tablas/tab_6_15_grilla_alpha.*`
- `outputs/tablas/tab_6_16_parametros.*`
- `outputs/tablas/tab_6_17_calibracion_dfl.*`
- `outputs/tablas/tab_6_18_metricas_prediccion.*`
- `outputs/tablas/tab_6_19_metricas_decision.*`
- `outputs/tablas/tab_6_20_contraste.*`
- `outputs/tablas/tab_6_21_sensibilidad.*`
- `outputs/tablas/tab_6_22_sensibilidad_caja.*`
- `outputs/figuras/fig_oe2_01_predicho_vs_real.png`
- `outputs/figuras/fig_oe2_02_costo_total_semanal.png`
- `outputs/figuras/fig_oe2_03_sensibilidad_caja.png`
- `outputs/figuras/fig_oe2_04_calibracion_dfl.png`

Código principal:

- `scripts/run_oe2.py`
- `src/dfl/models.py`
- `src/dfl/costs.py`
- `src/dfl/optimizer.py`
- `src/dfl/evaluation.py`

## 7. Limitaciones y siguiente paso

La evaluación se apoyó en 52 semanas de prueba de un único período y en una sola ventana de validación de 21 semanas. El modelo fue lineal y el sesgo se calibró con una grilla de desplazamientos relativos.

El siguiente paso, OE4, debe comparar el sistema completo frente a la práctica actual usando el costo total de la decisión, no solo el sobrecosto. El predictor de referencia será el calibrado con DFL.
