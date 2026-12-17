# Despliegue del OE3

## Topología

- Base de datos: Neon PostgreSQL.
- Backend: Render, servicio web Docker.
- Frontend: Cloudflare Pages, build estático de Vite.

Archivos de despliegue:

- `render.yaml`
- `backend/Dockerfile`
- `frontend/wrangler.toml`
- `frontend/public/_redirects`

## 0. Repositorio

Render y Cloudflare Pages despliegan desde Git. Antes de crear los servicios, confirmar que los
cambios del OE3 estén commiteados y publicados en el repositorio remoto.

## 1. Neon

El proyecto de Neon ya está creado.

Usar dos cadenas:

- `DATABASE_URL`: conexión agrupada, con prefijo `postgresql+psycopg://`, para la aplicación.
- `DATABASE_URL_DIRECT`: conexión directa, con prefijo `postgresql+psycopg://`, para Alembic.

Ambas deben conservar `sslmode=require`.

## 2. Render

1. Crear un Web Service conectado al repositorio.
2. Elegir Ohio como región para coincidir con Neon.
3. Configurar el servicio como Docker.
4. Usar `render.yaml` como Blueprint o configurar los campos equivalentes.
5. Completar las variables que el Blueprint deja vacías:

```text
DATABASE_URL
DATABASE_URL_DIRECT
JWT_SECRET
CORS_ORIGINS
```

`CORS_ORIGINS` se actualiza cuando exista la URL de Cloudflare Pages.

6. Verificar el health check:

```text
GET /api/v1/health
```

7. Ejecutar las migraciones desde la consola de Render:

```powershell
alembic upgrade head
alembic current
```

8. Verificar la conexión a la base:

```text
GET /api/v1/health/db
```

El servicio gratuito de Render se suspende tras 15 minutos de inactividad. El primer request
puede tardar en despertar.

## 3. Cloudflare Pages

1. Crear un proyecto en Cloudflare Pages conectado al repositorio.
2. Configurar:

- Root directory: `frontend`
- Build command: `npm run build`
- Output directory: `dist`

3. Agregar la variable:

```text
VITE_API_BASE_URL=https://<servicio-render>.onrender.com
```

4. Configurar la redirección SPA. El archivo `frontend/public/_redirects` ya contiene:

```text
/* /index.html 200
```

5. Publicar y copiar la URL `*.pages.dev`.

## 4. Cerrar CORS

En Render, actualizar `CORS_ORIGINS` con la URL pública de Cloudflare Pages:

```text
CORS_ORIGINS=https://<proyecto>.pages.dev
```

Guardar y redeployar el backend.

## 5. Verificación final

- Login con el administrador.
- Descarga de plantilla.
- Carga de una semana.
- Predicción de caja t+2.
- Generación de plan.
- Aprobación, ajuste o rechazo.
- Consulta del historial del plan.
- Revisión de logs y auditoría.

## Consideraciones

- Render Free duerme el backend. Para la sustentación, despertarlo antes de la demo.
- Neon Free tiene 1 GB de almacenamiento y 100 CU-hours por proyecto al mes.
- El almacenamiento de archivos de Render es efímero en el plan gratuito. Para el MVP de la
  tesis es aceptable; para producción se debe mover a almacenamiento persistente.
- No subir `.env`, cadenas de conexión ni secretos al repositorio.
