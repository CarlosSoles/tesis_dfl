# Plan de trabajo del OE3

## Infraestructura definida

- Base de datos: PostgreSQL en Neon.
- Backend: FastAPI en Render.
- Frontend: React y Vite en Cloudflare Pages.
- Desarrollo local: PostgreSQL, backend y frontend en Docker Compose o en local.
- No se usará Supabase.

La especificación funcional y técnica está en
[especificacion_producto_software.md](especificacion_producto_software.md).

## Fase 0. Preparación del repositorio y del entorno

Tareas:

- Crear la estructura `backend/`, `frontend/` y `database/`.
- Configurar el entorno local con PostgreSQL en Docker.
- Configurar FastAPI, SQLAlchemy, Alembic, Pydantic y variables de entorno.
- Configurar React, Vite, TypeScript y Tailwind.
- Configurar ruff, black, mypy, pytest, ESLint y Vitest.
- Crear el proyecto en Neon y obtener la cadena de conexión.
- Crear el Web Service en Render.
- Crear el proyecto de Cloudflare Pages.
- Configurar ramas, commits y revisión.

Entregable: proyecto que levanta backend, frontend y base de datos local, con los tres entornos de despliegue creados.

## Fase 1. Base de datos, autenticación y carga semanal

Tareas:

- Crear tablas `users`, `weekly_files`, `raw_orders`, `weekly_features` y `audit_log`.
- Implementar migraciones con Alembic.
- Implementar login con JWT y roles.
- Implementar carga de archivo semanal Excel o CSV.
- Validar estructura, duplicados, tipos, fechas y reglas de negocio.
- Guardar archivo original, hash y bitácora de errores.
- Construir los 18 predictores de la semana t.

Entregable: un usuario autenticado carga el archivo semanal y recibe un reporte de validación.

## Fase 2. Servicio de modelo y predicción

Tareas:

- Exportar el modelo de OE2 a un artefacto JSON con coeficientes, escalador, `alpha`, `delta`, variables, versión y hash.
- Crear la tabla `model_registry` y la ruta de artefactos.
- Implementar `ModelService` para cargar el modelo activo al iniciar FastAPI.
- Implementar `predict_cash`.
- Validar que el orden y nombre de las 18 variables coincidan con el artefacto.
- Registrar la versión del modelo en cada predicción.
- Crear el endpoint `POST /api/v1/weeks/{week}/predict-cash`.

Entregable: backend que devuelve la caja al inicio de la semana t+2 y registra la versión del modelo.

## Fase 3. Optimizador y plan semanal

Tareas:

- Reutilizar `optimizer.resolver_mochila` y `costs.costo_de_plan`.
- Implementar el servicio de asignación con la caja proyectada como capacidad.
- Generar acciones por orden: comprar, financiar o postergar.
- Calcular costo esperado, margen no realizado y nivel de atención.
- Persistir `purchase_plans` y `plan_items`.
- Crear endpoints para generar, consultar y listar planes.
- Registrar la versión del modelo y la fecha de generación.

Entregable: sistema que genera un plan semanal completo a partir de la caja proyectada.

## Fase 4. Interfaz web y decisión del comprador

Tareas:

- Pantalla de login.
- Dashboard semanal con caja proyectada y estado del plan.
- Pantalla de carga de archivo y reporte de validación.
- Pantalla de revisión del plan por orden.
- Acciones aprobar, ajustar o rechazar.
- Registro del motivo del ajuste.
- Historial de planes y decisiones.
- Pantalla de administración de usuarios y modelo activo.

Entregable: el comprador revisa el plan, decide y deja trazabilidad completa.

## Fase 5. Pruebas, despliegue y cierre

Tareas:

- Pruebas unitarias de predictor, optimizador y validaciones.
- Pruebas de integración con PostgreSQL.
- Prueba de flujo completo: carga, predicción, plan y decisión.
- Pruebas end-to-end con Playwright.
- Documentación OpenAPI y README.
- Configurar variables de entorno en Render: `DATABASE_URL`, `JWT_SECRET`, `CORS_ORIGINS` y claves del modelo.
- Configurar build y salida del frontend en Cloudflare Pages.
- Configurar `VITE_API_BASE_URL` en Cloudflare Pages.
- Ejecutar migraciones de Alembic en Neon antes de liberar.
- Configurar health checks, logs y backups.
- Preparar demo para la sustentación.

Entregable: sistema desplegado en Neon, Render y Cloudflare Pages, documentado y demostrable.

## Orden técnico

1. Base de datos y migraciones.
2. Autenticación.
3. Carga y validación de archivos.
4. Construcción de features.
5. Exportación y carga del modelo.
6. Predicción de caja.
7. Optimizador y plan.
8. Persistencia de la decisión.
9. Frontend.
10. Pruebas y despliegue.

No se empieza por la interfaz. Primero debe funcionar el flujo backend completo con datos reales de una semana.

## Criterios de terminado del OE3

- El comprador carga un archivo semanal y ve errores de validación.
- El sistema predice la caja al inicio de t+2 con el modelo versionado.
- El optimizador genera un plan con acciones por orden.
- El comprador aprueba, ajusta o rechaza el plan.
- La decisión y su resultado quedan auditados.
- El sistema funciona con PostgreSQL en Neon.
- El backend está desplegado en Render.
- El frontend está desplegado en Cloudflare Pages.
- Las pruebas automáticas pasan.
- La documentación y la demo están listas.
