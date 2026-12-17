# Frontend DFL

Interfaz web del sistema de asignación de compras.

Incluye inicio de sesión, carga semanal, predicción de caja, generación de plan y registro de la
decisión del comprador.

## Desarrollo local

```powershell
cd frontend
npm install
npm run dev
```

La aplicación queda en http://localhost:5173.

El archivo `.env` debe contener:

```text
VITE_API_BASE_URL=http://localhost:8000
```

## Build para Cloudflare Pages

```powershell
npm run build
```

La salida queda en `dist`.

Variables de entorno:

- Build command: `npm run build`
- Output directory: `dist`
- `VITE_API_BASE_URL`: URL pública del backend en Render.

Configurar la redirección SPA de Cloudflare Pages hacia `index.html`.
