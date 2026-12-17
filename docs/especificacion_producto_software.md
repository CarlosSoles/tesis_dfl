# Especificación del producto software

## 1. Propósito

Este documento define el producto software del objetivo específico 3 de la tesis:

> Sistema inteligente basado en Decision Focused Learning para asignar compras según la disponibilidad de caja en Grupo Cimenta, Trujillo, 2026.

El producto es un **sistema de soporte a la decisión (DSS) web**, no un comprador autónomo. Predice la caja al inicio de la semana planificada, propone un plan de compras y permite que el comprador lo revise, ajuste o rechace. La decisión final sigue siendo humana.

## 2. Problema que resuelve

Grupo Cimenta compra al contado y cobra a crédito. Cada semana debe decidir qué pedidos confirmados atender con caja propia, cuáles financiar con factoring y cuáles postergar. Hoy la decisión depende del criterio del comprador y no existe una proyección formal de caja ni una comparación cuantificada del costo total de cada alternativa.

El sistema debe responder semanalmente:

- ¿Cuánta caja se espera al inicio de la semana t+2?
- ¿Qué pedidos conviene pagar con caja propia?
- ¿Qué pedidos conviene financiar o postergar?
- ¿Cuál es el costo total esperado del plan?
- ¿Qué decisión tomó finalmente el comprador y con qué resultado?

## 3. Usuarios y roles

| Rol | Uso principal |
|---|---|
| Comprador | Carga archivos, revisa la caja proyectada, aprueba o ajusta el plan semanal. |
| Administrador | Gestiona usuarios, versiones del modelo, reentrenamientos y configuración. |
| Auditor o consulta | Revisa historial de planes, decisiones y trazabilidad sin modificar el plan. |

## 4. Alcance del MVP

El MVP debe incluir:

1. Autenticación y control de acceso por roles.
2. Carga semanal de archivos de pedidos, caja, cuentas por cobrar y cuentas por pagar.
3. Validación e ingestión de archivos.
4. Construcción de las 18 variables predictoras de la semana t.
5. Predicción de la caja al inicio de la semana t+2 mediante el modelo DFL-calibración.
6. Generación del plan semanal de compras mediante mochila 0-1.
7. Visualización de la caja proyectada, el plan y el sustento de cada recomendación.
8. Registro de la decisión del comprador: aprobar, ajustar o rechazar.
9. Historial de planes, decisiones y resultados.
10. Registro de la versión del modelo usada en cada predicción.
11. Endpoints de salud y documentación OpenAPI.

## 5. Fuera de alcance

No forman parte del MVP:

- ejecutar compras reales en nombre de la empresa;
- negociar plazos con proveedores;
- integrarse con bancos o sistemas contables;
- emitir facturas o gestionar cobranzas;
- sustituir la decisión final del comprador;
- entrenar el modelo dentro de una petición HTTP;
- funcionar como aplicación móvil;
- soportar múltiples empresas en la primera versión.

## 6. Arquitectura de referencia

El sistema mantiene la arquitectura de tres capas definida en la tesis.

```mermaid
flowchart LR
    U[Comprador / Administrador] --> FE[React + Tailwind<br/>Cloudflare Pages]
    FE --> API[FastAPI<br/>Render]
    API --> DB[(PostgreSQL<br/>Neon)]
    API --> MS[Model Service]
    MS --> ART[Repositorio de modelos versionados]
    API --> OPT[Servicio de optimización 0-1]
    OPT --> DB
    FE --> API
    API --> AUD[(Auditoría)]
```

### Capas

- **Presentación:** React con TypeScript y Tailwind CSS.
- **Lógica analítica:** FastAPI, servicios de predicción, optimización y validación.
- **Datos:** PostgreSQL para datos operativos, planes, decisiones y auditoría.

### Flujo semanal

1. El comprador carga el archivo semanal.
2. El backend valida estructura, tipos, duplicados y reglas de negocio.
3. Se construyen los 18 predictores de la semana t.
4. El modelo estima la caja al inicio de la semana t+2.
5. El optimizador usa esa caja proyectada como presupuesto.
6. El sistema propone qué pedidos comprar, financiar o postergar.
7. El comprador revisa, aprueba o ajusta el plan.
8. La decisión y su resultado quedan registrados para auditoría y reentrenamiento.

## 7. Tecnologías

### Backend

- Python 3.11 o superior. El proyecto usará una versión fijada en `pyproject.toml`.
- FastAPI.
- Uvicorn.
- Pydantic v2 para validación de entrada y salida.
- SQLAlchemy 2.x.
- Alembic para migraciones.
- psycopg 3 como driver de PostgreSQL.
- pandas y NumPy para procesamiento de datos.
- SciPy para el optimizador de mochila.
- python-jose o PyJWT y passlib o argon2-cffi para autenticación.
- pytest y httpx para pruebas.
- ruff, black y mypy para calidad de código.

### Base de datos

- PostgreSQL 16 o superior.
- Desarrollo local con Docker.
- Producción en Neon PostgreSQL.
- No se requiere Supabase para el funcionamiento del sistema.

### Frontend

- React con TypeScript.
- Vite como herramienta de desarrollo.
- Despliegue en Cloudflare Pages.
- Tailwind CSS.
- TanStack Query para estado remoto.
- React Hook Form y Zod para formularios y validación.
- Recharts para visualización.
- Vitest para pruebas unitarias.
- Playwright para pruebas end-to-end.

### Infraestructura

- Docker y Docker Compose para desarrollo local.
- GitHub Actions para integración continua.
- Neon PostgreSQL para la base de datos.
- Render para el backend.
- Cloudflare Pages para el frontend.
- Variables de entorno para configuración y secretos.

## 8. Modelo de datos

Tablas mínimas:

| Tabla | Contenido |
|---|---|
| `users` | Usuarios, rol y estado. |
| `weekly_files` | Archivos cargados, semana, estado y hash. |
| `raw_orders` | Líneas de pedido normalizadas. |
| `weekly_features` | 18 predictores y variable objetivo cuando esté disponible. |
| `predictions` | Caja proyectada, versión del modelo y fecha de generación. |
| `purchase_plans` | Plan semanal, estado y costo esperado. |
| `plan_items` | Pedido, acción recomendada, costo, margen y motivo. |
| `buyer_decisions` | Aprobación, ajuste o rechazo del comprador. |
| `model_registry` | Versión, ruta, hash, métricas y estado activo. |
| `retraining_runs` | Fecha, datos usados, métricas y modelo promovido. |
| `audit_log` | Usuario, acción, fecha, entidad y detalle. |

### Reglas de datos

- Las semanas se identifican con semana ISO.
- La unidad de análisis es la semana operativa.
- La unidad de decisión es la orden de compra.
- Las fechas de negocio se interpretan en `America/Lima`.
- Los montos monetarios se almacenan con tipo `NUMERIC`, no con punto flotante.
- La variable objetivo se denomina `caja_objetivo_h2` y representa la caja al inicio de la semana t+2.
- Las 18 variables predictoras deben conservar el mismo orden y nombre que el artefacto del modelo.

## 9. Cómo el sistema consume el modelo

### 9.1. Entrenamiento fuera de línea

El modelo no se entrena en el backend. Se entrena en el pipeline de ciencia de datos:

```powershell
.\.venv\Scripts\python.exe scripts\run_pipeline.py
.\.venv\Scripts\python.exe scripts\run_oe2.py
```

El resultado es un artefacto versionado con:

- tipo de modelo;
- lista ordenada de predictores;
- media y desviación del escalador;
- coeficientes e intercepto;
- parámetro de regularización `alpha`;
- sesgo de calibración `delta`;
- fecha de entrenamiento;
- partición usada;
- métricas de validación y prueba;
- hash del artefacto.

### 9.2. Artefacto

Se recomienda un artefacto JSON o NPZ con los coeficientes del modelo lineal y el sesgo de calibración. No es necesario guardar un `pickle` si el modelo es una regresión ridge con calibración escalar.

Estructura mínima:

```json
{
  "model_id": "caja_dfl_v1",
  "model_type": "ridge_mse_plus_delta",
  "target": "caja_objetivo_h2",
  "target_label": "Caja al inicio de la semana t+2 (S/)",
  "features": ["compra_semana_soles", "venta_semana_soles", "..."],
  "scaler_mean": [0.0, 0.0, "..."],
  "scaler_std": [1.0, 1.0, "..."],
  "beta": [0.0, 0.0, "..."],
  "intercept": 0.0,
  "alpha": 100.0,
  "delta": 136108.67,
  "trained_until": "2025-12-29",
  "validation_cost_total": 7630.58,
  "checksum": "sha256:..."
}
```

### 9.3. Carga en el backend

- El backend carga el modelo activo al iniciar.
- El modelo se mantiene en memoria y no se lee desde disco en cada petición.
- Si el artefacto falta, está corrupto o no coincide con la lista de predictores, el servicio de predicción debe fallar de forma controlada con HTTP 503.
- El backend no debe aceptar artefactos subidos por usuarios sin validación administrativa.
- La versión del modelo se registra en cada predicción y en cada plan.

### 9.4. Predicción

El servicio de predicción recibe los 18 predictores de la semana t, aplica el escalador y calcula:

```text
prediccion_base = suma(beta_j * x_j_escalado) + intercepto
caja_proyectada = prediccion_base + delta
```

`caja_proyectada` es la disponibilidad de caja esperada al inicio de la semana t+2.

### 9.5. Optimización

El optimizador recibe:

- las órdenes de compra de la semana t+2;
- la caja proyectada como capacidad;
- el costo, la venta y la utilidad de cada orden.

Resuelve una mochila 0-1 que maximiza el margen bajo la restricción de caja y devuelve una acción por orden:

- comprar con caja propia;
- financiar con factoring;
- postergar.

El optimizador no predice la caja. La predicción y la optimización son servicios separados.

### 9.6. Reentrenamiento

- El reentrenamiento se ejecuta fuera del horario de atención o mediante un proceso administrativo.
- Se compara MSE contra DFL-calibración en validación temporal.
- Solo se promueve una nueva versión si mejora la métrica de decisión definida por la tesis.
- La promoción queda registrada en `model_registry` y `audit_log`.
- La versión anterior se conserva para rollback.

## 10. API mínima

| Método | Ruta | Uso |
|---|---|---|
| `POST` | `/api/v1/auth/login` | Inicio de sesión. |
| `POST` | `/api/v1/weekly-files` | Carga y validación de archivo semanal. |
| `GET` | `/api/v1/weekly-files/{id}` | Estado y errores de validación. |
| `GET` | `/api/v1/weeks/{week}/features` | Predictores de la semana. |
| `POST` | `/api/v1/weeks/{week}/predict-cash` | Predicción de caja. |
| `POST` | `/api/v1/weeks/{week}/plans` | Generación del plan. |
| `GET` | `/api/v1/plans/{id}` | Detalle del plan. |
| `POST` | `/api/v1/plans/{id}/decisions` | Aprobar, ajustar o rechazar. |
| `GET` | `/api/v1/plans/{id}/history` | Historial y auditoría. |
| `GET` | `/api/v1/models/active` | Modelo activo y métricas. |
| `POST` | `/api/v1/models/retrain` | Solicitud administrativa de reentrenamiento. |
| `GET` | `/api/v1/health` | Estado del servicio y de la base. |

### Ejemplo de respuesta de predicción

```json
{
  "week": "2026-S02",
  "model_version": "caja_dfl_v1",
  "target": "caja_objetivo_h2",
  "cash_projection": 512345.67,
  "generated_at": "2026-01-05T08:00:00-05:00"
}
```

### Ejemplo de respuesta de plan

```json
{
  "plan_id": "PLAN-2026-S02",
  "week": "2026-S02",
  "model_version": "caja_dfl_v1",
  "cash_projection": 512345.67,
  "items": [
    {
      "order_id": "443600011",
      "action": "comprar",
      "cost": 822.55,
      "margin": 403.90,
      "reason": "mayor margen por sol de caja"
    }
  ],
  "expected_total_cost": 0.0,
  "expected_attention": 0.0
}
```

## 11. Interfaz web

Pantallas mínimas:

1. Inicio de sesión.
2. Panel semanal con caja proyectada y estado del plan.
3. Carga de archivo y reporte de validación.
4. Revisión del plan por orden.
5. Detalle de la recomendación y del costo esperado.
6. Historial de decisiones.
7. Administración de usuarios y modelos.

Reglas de interfaz:

- La decisión final siempre debe ser explícita.
- El comprador debe poder ajustar una recomendación y registrar el motivo.
- Las cifras deben mostrar unidad y período.
- Los estados de carga, error y vacío deben ser visibles.
- La interfaz debe ser usable en escritorio y adaptable a pantallas pequeñas.
- Los colores no pueden ser el único medio para indicar una alerta.

## 12. Seguridad

- Autenticación con JWT y expiración corta.
- Contraseñas con hash argon2 o bcrypt.
- Autorización por rol.
- Secretos en variables de entorno, nunca en el repositorio.
- Validación de archivos por extensión, MIME, tamaño y número de filas.
- Límite de tamaño de carga.
- Consultas parametrizadas mediante SQLAlchemy.
- CORS restringido al dominio del frontend.
- Rate limiting en login y carga de archivos.
- Registro de auditoría inmutable para acciones sensibles.
- No exponer datos de clientes ni proveedores en logs.
- Backups y política de retención de la base de datos.

## 13. Buenas prácticas de programación

### Código

- Tipado estático en Python y TypeScript.
- ruff, black y mypy en integración continua.
- Funciones pequeñas y nombres explícitos.
- Separación en capas: `api`, `services`, `repositories`, `domain`, `models`.
- Inyección de dependencias para base de datos y servicios.
- Sin lógica de negocio en controladores de FastAPI.
- Sin credenciales ni rutas absolutas en el código.
- Manejo centralizado de errores y respuestas consistentes.
- No usar `pickle` para artefactos no confiables.

### Base de datos

- Migraciones con Alembic.
- Restricciones de integridad y llaves foráneas.
- Índices en semana, orden, estado y fechas.
- Transacciones en operaciones que modifican plan y decisión.
- Ninguna consulta de datos desde el frontend sin pasar por la API.
- Prohibido construir SQL con concatenación de cadenas.

### Pruebas

- Pruebas unitarias para escalador, predictor, optimizador y reglas de validación.
- Pruebas de integración con PostgreSQL de prueba.
- Pruebas contractuales para el artefacto del modelo.
- Pruebas de humo para el flujo semanal completo.
- Pruebas end-to-end para carga, predicción y decisión.
- Cobertura mínima acordada para servicios críticos.
- Casos de regresión para los resultados de la tesis.

### Datos y modelo

- Semilla fija en entrenamiento.
- Versiones de datos, código y modelo trazables.
- Prohibido usar la prueba para seleccionar hiperparámetros.
- Prohibido entrenar dentro de una petición HTTP.
- Validar que el orden de los predictores coincida con el artefacto.
- Registrar la versión del modelo en cada plan.
- Monitorear cambios en la distribución de variables y errores de predicción.

### Git y colaboración

- Ramas por funcionalidad.
- Commits pequeños y descriptivos.
- Pull request con revisión.
- ADR para decisiones de arquitectura.
- README y OpenAPI actualizados.
- No subir archivos de datos sensibles, secretos ni artefactos generados.

## 14. Despliegue y operación

### 14.1. Topología

- **Base de datos:** PostgreSQL gestionado en Neon.
- **Backend:** FastAPI desplegado como Web Service en Render.
- **Frontend:** React y Vite desplegados como sitio estático en Cloudflare Pages.
- **Desarrollo local:** PostgreSQL y backend en Docker Compose, con frontend en Vite.

### 14.2. Neon

- Crear un proyecto independiente para desarrollo y otro para producción.
- Usar la cadena de conexión con `sslmode=require`.
- Usar el endpoint de conexión agrupada para las peticiones del backend.
- Ejecutar las migraciones de Alembic antes de liberar una versión.
- Respetar los límites del plan gratuito: 1 GB de almacenamiento por proyecto y 100 CU-hours mensuales.
- No guardar objetos grandes en PostgreSQL. Las imágenes o documentos deben ir a almacenamiento externo.

### 14.3. Render

- Crear un Web Service conectado al repositorio.
- Configurar `DATABASE_URL` como variable de entorno.
- Configurar `JWT_SECRET`, `CORS_ORIGINS` y las claves del modelo como variables de entorno.
- Comando de build: instalar dependencias de Python.
- Comando de inicio: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
- Health check: `GET /api/v1/health`.
- Tener en cuenta que el servicio gratuito se suspende tras 15 minutos de inactividad y puede tardar en despertar.

### 14.4. Cloudflare Pages

- Conectar el repositorio o publicar el frontend desde la carpeta `dist`.
- Comando de build: `npm run build`.
- Directorio de salida: `dist`.
- Configurar `VITE_API_BASE_URL` con la URL pública del backend en Render.
- Configurar la regla de redirección de SPA para que las rutas de React caigan en `index.html`.
- Restringir CORS en Render al dominio de Cloudflare Pages.

### 14.5. Operación

- Health check de API y base de datos.
- Rollback de aplicación y de modelo.
- Backups y política de retención de Neon.
- Monitoreo de errores y latencia.
- Registro estructurado en JSON con identificador de petición.
- Alertas ante caída de la base, fallo del modelo o errores de validación.

## 15. Criterios de aceptación del OE3

El OE3 se considera cumplido cuando:

1. Un usuario autorizado carga un archivo semanal y obtiene un reporte de validación.
2. El sistema construye los 18 predictores con el mismo orden del modelo.
3. El endpoint de predicción devuelve la caja al inicio de t+2 y la versión del modelo.
4. El optimizador devuelve un plan con acciones por orden y costo esperado.
5. El comprador puede aprobar, ajustar o rechazar el plan.
6. La decisión y su resultado quedan registrados y son auditables.
7. El sistema funciona con PostgreSQL en Neon, backend en Render y frontend en Cloudflare Pages.
8. Las pruebas automáticas pasan y la documentación OpenAPI está disponible.
9. El artefacto activo puede rastrearse hasta el entrenamiento que lo produjo.
10. El sistema no usa la base de prueba para entrenar ni calibrar.

## 16. Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Caída de Neon | Usar PostgreSQL local en Docker para desarrollo y monitorear el estado del servicio. |
| Render Free duerme el backend | Aceptar el arranque en frío en demo o usar un plan pagado. |
| Límites de almacenamiento o CU-hours de Neon | Monitorear consumo y mantener los datos dentro del plan gratuito. |
| Diferencia entre entorno local y producción | Usar las mismas versiones de PostgreSQL, variables de entorno y migraciones. |
| Artefacto de modelo incompatible | Validar esquema, orden de variables y hash al iniciar. |
| Fuga de datos de prueba | Separar entrenamiento, validación y prueba por fecha objetivo. |
| Error de carga del comprador | Validación previa con reporte de filas y reglas. |
| Cambio de régimen en caja | Monitoreo de deriva y reentrenamiento controlado. |
| Baja adopción por parte del comprador | Interfaz simple, explicable y con control humano. |

## 17. Hoja de ruta sugerida

1. **Fase 0:** repositorio, Docker, FastAPI, React y PostgreSQL local.
2. **Fase 1:** base de datos, autenticación, carga y validación semanal.
3. **Fase 2:** features, artefacto del modelo, servicio de predicción y registro de versiones.
4. **Fase 3:** optimizador, plan semanal y persistencia.
5. **Fase 4:** interfaz web, decisión del comprador y auditoría.
6. **Fase 5:** pruebas, despliegue en Neon, Render y Cloudflare Pages, documentación y demo.

## 18. Documentación relacionada

- [Decisiones metodológicas](decisiones_metodologicas.md)
- [Diccionario de variables](diccionario_variables.md)
- [Implementación del OE2](oe2_implementacion.md)
- [Plan de trabajo del OE3](plan_trabajo_oe3.md)
- [Implementación del OE3](oe3_implementacion.md)
- [Despliegue](despliegue.md)
- [README del proyecto](../README.md)
