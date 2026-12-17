# Backend DFL

API FastAPI del sistema de asignación de compras según disponibilidad de caja.

## Requisitos

- Python 3.12 o superior.
- PostgreSQL en Neon.
- Variables de entorno del archivo `.env`.

## Ejecución rápida

```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

API: http://localhost:8000

Swagger: http://localhost:8000/docs

Base de datos: http://localhost:8000/api/v1/health/db

## Desarrollo local

```powershell
cd backend
Copy-Item .env.example .env
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

Si `pip` se queda resolviendo dependencias, se puede instalar con `uv`:

```powershell
uv pip install --python .\.venv\Scripts\python.exe -r requirements-dev.txt
```

Ejecutar migraciones y servidor:

```powershell
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

Documentación interactiva: http://localhost:8000/docs

## Base de datos

Las migraciones se ejecutan contra la URL directa de Neon configurada en `DATABASE_URL_DIRECT`. La aplicación usa la URL agrupada de `DATABASE_URL`.

```powershell
alembic upgrade head
alembic current
```

## Usuario administrador

El administrador se crea con variables de entorno. No guardar la contraseña en el repositorio.

```powershell
$env:ADMIN_USERNAME = "admin"
$env:ADMIN_PASSWORD = "tu-contraseña"
$env:ADMIN_EMAIL = "admin@cimenta.local"
python -m app.cli.seed_admin
```

## Importación histórica

```powershell
python -m app.cli.import_history
python -m app.cli.import_history_details
```

La primera carga órdenes y semanas de features desde el dataset depurado. La segunda carga líneas de pedido y caja diaria desde el Excel del proyecto.

## Modelo

El artefacto se exporta desde la raíz del repositorio:

```powershell
.\.venv\Scripts\python.exe scripts\export_model_artifact.py
```

El archivo queda en `backend/models/caja_dfl_v1.json`.

## Endpoints principales

| Método | Ruta | Uso |
|---|---|---|
| POST | `/api/v1/auth/login` | Inicio de sesión. |
| GET | `/api/v1/auth/me` | Usuario autenticado. |
| GET | `/api/v1/weekly-files/template` | Plantilla Excel semanal. |
| POST | `/api/v1/weekly-files` | Carga y validación semanal. |
| GET | `/api/v1/weekly-files` | Lista de archivos. |
| GET | `/api/v1/weekly-files/{id}` | Detalle de un archivo. |
| GET | `/api/v1/weekly-files/{id}/download` | Descargar el archivo cargado. |
| POST | `/api/v1/weeks/{week_iso}/predict-cash` | Predicción de caja t+2. |
| GET | `/api/v1/weeks/{week_iso}/planning-context` | Contexto de la semana objetivo. |
| GET | `/api/v1/predictions` | Historial de predicciones. |
| GET | `/api/v1/models/active` | Metadatos del modelo. |
| GET | `/api/v1/models` | Versiones registradas del modelo. |
| POST | `/api/v1/models/{id}/activate` | Activar una versión del modelo. |
| POST | `/api/v1/plans` | Generar plan semanal. |
| GET | `/api/v1/plans` | Lista de planes. |
| GET | `/api/v1/plans/{id}` | Detalle del plan. |
| PATCH | `/api/v1/plans/{id}/items` | Ajustar órdenes y recalcular el plan. |
| POST | `/api/v1/plans/{id}/decisions` | Aprobar, ajustar o rechazar. |
| GET | `/api/v1/users` | Listar usuarios. |
| POST | `/api/v1/users` | Crear usuario. |
| PATCH | `/api/v1/users/{id}` | Actualizar rol, correo o estado. |
| POST | `/api/v1/users/{id}/reset-password` | Restablecer contraseña. |
| GET | `/api/v1/audit-logs` | Historial de auditoría. |

## Plantilla semanal

`PEDIDOS`:

`OC`, `CLIENTE`, `RUBRO`, `PROVEEDOR`, `MATERIAL`, `FECHA O/C`, `FECHA ENTREGA`, `LEAD TIME`, `TOTAL COMPRA`, `TOTAL VENTA + IGV`, `UTILIDAD`, `TIPO DE COMPRA`, `DIAS_DIFERIDOS`, `CANTIDAD`, `UM`.

`CAJA`:

`FECHA`, `DINERO EN CUENTA`, `CUENTAS POR COBRAR`, `CUENTAS POR PAGAR`.

## Pruebas

```powershell
pytest
ruff check app tests
black --check app tests
```

## Estructura

```text
app/
├── api/          endpoints y dependencias HTTP
├── cli/          seed e importación histórica
├── core/         configuración y seguridad
├── db/           sesión, base y modelos ORM
├── domain/       reglas de negocio
├── ml/           modelo, features, optimizador y costos
├── repositories/ acceso a datos
├── schemas/      contratos Pydantic
└── services/     casos de uso
```
