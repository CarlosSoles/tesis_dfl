# OE3 implementado

## Estado

El backend del OE3 quedó funcional sobre Neon y el frontend quedó compilando con React, Vite y Tailwind. El despliegue en Render y Cloudflare Pages está pendiente.

## Base de datos

Migraciones aplicadas en Neon:

- `58aabae2f95d`: tablas `users`, `weekly_files`, `raw_orders`, `weekly_features` y `audit_log`.
- `a0e374d52b10`: campo `username` en `users`.
- `7a51514143cf`: tablas `raw_order_lines` y `weekly_cash`.
- `d7547f16daa8`: tablas `purchase_plans`, `plan_items` y `buyer_decisions`.
- `3d75c5ce217c`: tablas `cash_predictions` y `model_registry`, más campos de ajuste en planes.

## Autenticación

- Usuario administrador creado con rol `admin`.
- Contraseña almacenada con bcrypt.
- Token JWT con expiración configurable.
- Endpoints:
  - `POST /api/v1/auth/login`
  - `GET /api/v1/auth/me`
- Dependencias de autorización por rol disponibles en el backend.

## Importación histórica

Se cargó el historial desde el dataset depurado del OE1 y la caja diaria del Excel:

```powershell
cd backend
.\.venv\Scripts\python.exe -m app.cli.import_history
.\.venv\Scripts\python.exe -m app.cli.import_history_details
```

Resultado:

- 157 archivos semanales históricos.
- 3 415 órdenes agregadas.
- 8 459 líneas de pedido.
- 1 096 días de caja.
- 155 semanas de features del modelo.

La importación es idempotente: si una semana ya existe, no se duplica.

## Carga semanal

El comprador descarga la plantilla y carga un archivo `.xlsx` con dos hojas:

- `PEDIDOS`: una fila por línea de pedido.
- `CAJA`: un registro por día.

Columnas de `PEDIDOS`:

`OC`, `CLIENTE`, `RUBRO`, `PROVEEDOR`, `MATERIAL`, `FECHA O/C`, `FECHA ENTREGA`, `LEAD TIME`, `TOTAL COMPRA`, `TOTAL VENTA + IGV`, `UTILIDAD`, `TIPO DE COMPRA`, `DIAS_DIFERIDOS`, `CANTIDAD`, `UM`.

Columnas de `CAJA`:

`FECHA`, `DINERO EN CUENTA`, `CUENTAS POR COBRAR`, `CUENTAS POR PAGAR`.

Endpoints:

- `GET /api/v1/weekly-files/template`
- `POST /api/v1/weekly-files`
- `GET /api/v1/weekly-files`
- `GET /api/v1/weekly-files/{id}`

La carga valida:

- extensión y tamaño del archivo;
- hojas y columnas obligatorias;
- fechas y valores numéricos;
- semana ISO de las órdenes y de la caja;
- valores negativos y tipos de compra;
- duplicados de contenido.

Cuando el archivo es válido, se guardan el archivo, las líneas, las órdenes, la caja y los 18 predictores.

## Consumo del modelo

El artefacto se exporta desde el modelo de OE2:

```powershell
.\.venv\Scripts\python.exe scripts\export_model_artifact.py
```

Archivo:

```text
backend/models/caja_dfl_v1.json
```

El artefacto contiene:

- variables en el orden del modelo;
- media y desviación del escalador;
- coeficientes e intercepto de la regresión ridge;
- sesgo de calibración `delta`;
- alpha, fechas, métricas y checksum.

El backend lo carga con `ModelService` y valida el checksum y la lista de variables. La predicción se expone en:

```text
POST /api/v1/weeks/{week_iso}/predict-cash
```

La caja proyectada corresponde a la semana t+2.

El registro de versiones se expone en:

- `GET /api/v1/models`
- `GET /api/v1/models/active`
- `POST /api/v1/models/{id}/activate`

El registro inicial se crea con:

```powershell
python -m app.cli.register_model --activate
```

La predicción queda persistida en `cash_predictions` y se consulta con:

```text
GET /api/v1/predictions
```

## Plan de compras

El plan usa:

- la caja proyectada para la semana t+2;
- las órdenes cargadas para la semana objetivo t+2;
- una mochila 0-1 para maximizar el margen bajo restricción de caja.

Endpoints:

- `POST /api/v1/plans`
- `GET /api/v1/plans`
- `GET /api/v1/plans/{id}`
- `POST /api/v1/plans/{id}/decisions`
- `PATCH /api/v1/plans/{id}/items`

Cada plan guarda caja proyectada, sobrecosto estimado, margen no realizado, costo total, nivel de atención, versión del modelo e ítems por orden.

Las decisiones disponibles son `approved`, `adjusted` y `rejected`. La decisión queda registrada en `buyer_decisions` y `audit_log`.

El ajuste del plan permite cambiar la acción por orden, recalcular el costo y comparar el plan original contra el ajustado. Los campos `original_*` y `original_action` conservan la referencia original.

## Historiales y administración

- `GET /api/v1/weeks/{week_iso}/planning-context`: muestra la semana objetivo, disponibilidad de features y órdenes.
- `GET /api/v1/predictions`: historial de predicciones.
- `GET /api/v1/weekly-files`: historial de archivos cargados.
- `GET /api/v1/weekly-files/{id}/download`: descarga del archivo original.
- `GET /api/v1/audit-logs`: historial de auditoría.
- `GET /api/v1/users`, `POST /api/v1/users`, `PATCH /api/v1/users/{id}`, `POST /api/v1/users/{id}/reset-password`: gestión de usuarios y roles.

## Frontend

La interfaz incluye:

- inicio de sesión;
- barra lateral con secciones explicadas;
- pantalla de inicio con el flujo de tres pasos;
- estado del modelo activo;
- descarga de plantilla, carga semanal e historial de archivos;
- predicción de caja t+2 e historial de predicciones;
- generación del plan, historial, detalle y ajuste por orden;
- aprobación o rechazo del plan;
- gestión de usuarios;
- versiones del modelo;
- auditoría.

Compila con:

```powershell
cd frontend
npm run build
```

## Verificación

- Migraciones: `3d75c5ce217c (head)`.
- `pytest`: 7 pruebas pasaron.
- `ruff`: sin errores.
- `npm run lint`: sin errores.
- `npm run build`: compilación correcta en `dist`.
- Conexión a Neon por conexión agrupada y directa: correcta.

## Despliegue preparado

Se agregaron `render.yaml`, `frontend/wrangler.toml` y `frontend/public/_redirects`. El paso a
paso está en [`despliegue.md`](despliegue.md).

Pendiente de ejecutar desde las cuentas:

- Crear el Web Service en Render y cargar las variables.
- Crear el proyecto en Cloudflare Pages y cargar `VITE_API_BASE_URL`.
- Actualizar `CORS_ORIGINS` con la URL de Cloudflare Pages.
- Ejecutar las migraciones en Render.
- Preparar la demo final.
