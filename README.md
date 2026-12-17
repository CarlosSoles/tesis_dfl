# Sistema DFL — Grupo Cimenta

Repositorio de trabajo del **objetivo específico 1** de la tesis *«Sistema inteligente basado en
Decision Focused Learning para asignar compras según la disponibilidad de caja en Grupo Cimenta,
Trujillo, 2026»*.

El OE1 consiste en construir el dataset que integre pedidos confirmados, disponibilidad de caja y
costos de la decisión, a nivel semanal y por categoría de producto, para el período 2024–2026.

---

## 1. Qué hay aquí

```
tesis_dfl/
├── data/
│   ├── raw/            DATASET_GRUPO_CIMENTA_2024_2026.xlsx (no se modifica)
│   ├── interim/        datos_depurados.parquet
│   └── processed/      panel_semanal · panel_rubro · panel_modelo
├── notebooks/          01 → 06, en orden de ejecución
├── src/dfl/            paquete con toda la lógica
├── backend/            API FastAPI, base de datos y pruebas
├── frontend/           interfaz React + Vite + TypeScript + Tailwind
├── outputs/
│   ├── figuras/        fig_6_01 … fig_6_09 (300 ppp)
│   ├── tablas/         tab_6_01 … tab_6_14 (CSV + XLSX)
│   └── logs/           bitácora de depuración
├── docs/               decisiones metodológicas, diccionario, especificación, plan e implementación del OE3, prompt del diagrama
├── requirements.txt
└── README.md
```

## 2. Cómo ejecutarlo

El entorno ya está creado en `.venv` (Python 3.14 con acceso a las librerías del sistema).
Para activarlo:

```powershell
cd tesis_dfl
.\.venv\Scripts\Activate.ps1
```

Dos formas de ejecutar, equivalentes:

```powershell
# a) notebooks, uno por uno, en Jupyter
jupyter lab

# b) todo el pipeline de una pasada, sin Jupyter
python scripts\run_pipeline.py

# c) control de calidad: ejecuta los 6 notebooks y reporta errores
python scripts\ejecutar_notebooks.py
```

> **Nota sobre dependencias.** En este equipo PyPI no está accesible, por eso el entorno se
> creó con `--system-site-packages` y `openpyxl` se copió desde el runtime local. Si más
> adelante hay red, `pip install -r requirements.txt` completa lo que falta (pyarrow,
> statsmodels, jupyterlab). Mientras tanto el proyecto funciona igual: cuando no hay pyarrow,
> las tablas se guardan en CSV en lugar de parquet, y `io.cargar_plano` lee la que exista.

Los notebooks se ejecutan **en orden**. Cada uno lee lo que dejó el anterior:

| # | Notebook | Produce | Tablas del capítulo 6 |
|---|---|---|---|
| 01 | `01_carga_y_diagnostico` | inventario, nulos, ficha del dataset | 6.1, 6.2 |
| 02 | `02_limpieza_y_reglas` | datos depurados + bitácora | 6.3 |
| 03 | `03_panel_semanal` | panel semanal, etiqueta, panel por rubro | 6.4, 6.5, 6.6 |
| 04 | `04_eda_univariado` | descriptivos, distribuciones, extremos | 6.7, 6.8 |
| 05 | `05_eda_bivariado` | correlaciones, VIF, déficit por año | 6.9, 6.10, 6.11 |
| 06 | `06_balance_particion` | partición temporal, diccionario, cierre | 6.12, 6.13, 6.14 |

Si se ejecuta desde la raíz del proyecto, cada notebook ajusta el `sys.path` solo.

## 3. Decisiones metodológicas clave

Están desarrolladas en [`docs/decisiones_metodologicas.md`](docs/decisiones_metodologicas.md).
Resumen:

1. **Unidad de análisis:** semana ISO, n = 157 (155 con objetivo).
2. **Objetivo:** caja al inicio de la semana t+2, con horizonte h = 2.
3. **Etiqueta:** clase de semana por tasa de cobertura (déficit / ajustada / holgada).
4. **18 predictores** en cuatro familias, sin variables posteriores al momento de decidir.
5. **Partición temporal:** entrenamiento 2024–2025, prueba 2026.
6. **Extremos:** no se eliminan; se tratan en el OE2.

## 4. Cómo se lee cada notebook

Cada notebook sigue la misma estructura, que es la que pide el asesor:

- **Objetivo del notebook** — qué se va a demostrar.
- **Evidencia** — la tabla o figura, con sus cifras exactas.
- **Análisis** — qué significa esa cifra, qué la causa y qué implica para la decisión de compra.

La regla es que ningún párrafo de análisis quede sin una cifra que lo respalde, y que ninguna cifra
quede sin una frase que la interprete.

## 5. Estado de los objetivos

- **OE2:** construido y ejecutado. Se comparó MSE contra DFL-calibración sobre 103 semanas de
  entrenamiento y 52 de prueba. La calibración redujo el costo total de la decisión 43,1 %
  frente al MSE (p = 0,0171) y elevó la atención de 94,3 % a 97,8 %. Detalle en
  [`docs/oe2_implementacion.md`](docs/oe2_implementacion.md).
- **OE3:** backend implementado y frontend compilando. Incluye autenticación, importación histórica,
  carga semanal, features, consumo del modelo DFL, optimizador y registro de decisiones. Detalle en
  [`docs/oe3_implementacion.md`](docs/oe3_implementacion.md).
- **OE4:** evaluación de las tres políticas con prueba pareada por semana (n = 52).

## 6. Reproducibilidad

- Semilla única y parámetros en `src/dfl/config.py`.
- Toda tabla y figura se regenera ejecutando los notebooks en orden.
- La bitácora de depuración queda en `outputs/logs/` para auditar cualquier cambio de cifras.

## 7. Software del OE3

La especificación está en [`docs/especificacion_producto_software.md`](docs/especificacion_producto_software.md)
y el plan de trabajo en [`docs/plan_trabajo_oe3.md`](docs/plan_trabajo_oe3.md). El estado de la
implementación está en [`docs/oe3_implementacion.md`](docs/oe3_implementacion.md).
El paso a paso de despliegue está en [`docs/despliegue.md`](docs/despliegue.md).

El esqueleto usa:

- PostgreSQL en Neon. El archivo `backend/.env` ya apunta a Neon.
- Backend FastAPI en `backend/`.
- Frontend React, Vite, TypeScript y Tailwind en `frontend/`.
- Render y Cloudflare Pages para el despliegue de producción.

El backend ya expone autenticación, carga semanal, predicción de caja, generación de plan y
registro de la decisión del comprador. El frontend incluye login, carga semanal, predicción y
revisión del plan.

### Cómo ejecutar en local

Abrir dos terminales de PowerShell.

**Terminal 1: backend**

```powershell
cd "C:\Users\Carlos Ahumada Soles\OneDrive\Documentos\tesis\salvemos la tesis\ejecucicon_tesis\tesis_dfl\backend"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

Verificar:

- API: http://localhost:8000
- Swagger: http://localhost:8000/docs
- Base de datos: http://localhost:8000/api/v1/health/db

**Terminal 2: frontend**

```powershell
cd "C:\Users\Carlos Ahumada Soles\OneDrive\Documentos\tesis\salvemos la tesis\ejecucicon_tesis\tesis_dfl\frontend"
npm install
npm run dev
```

Abrir http://localhost:5173 e iniciar sesión con el usuario administrador.

Si el entorno del backend no existe en otra máquina:

```powershell
cd backend
python -m venv .venv
uv pip install --python .\.venv\Scripts\python.exe -r requirements-dev.txt
```

Si la base de datos todavía no tiene las migraciones aplicadas:

```powershell
cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head
```

Para detener cualquiera de los dos procesos, usar `Ctrl+C` en su terminal.
