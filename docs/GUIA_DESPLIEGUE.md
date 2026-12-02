# Guía de despliegue en Render.com (paso a paso)

Orden obligatorio: **1) Base de datos → 2) API → 3) Frontend → 4) conectar CORS → 5) verificar**.

## 0. Antes de empezar

1. Sube el proyecto a GitHub (la raíz del repo es la carpeta `RetailOmnicanal_FullStack`, con `backend/` y `frontend/`).
2. Comprueba que NO se suben `.env`, `node_modules/`, `__pycache__/`, `db.sqlite3` (ya están en los `.gitignore`).
3. Prueba local (evidencia para la defensa):
   ```bash
   cd backend && python manage.py check && python manage.py test inventario -v 2
   ```
   Guarda una captura de la salida (`OK`).

## 1. Base de datos PostgreSQL

Render → **New + → PostgreSQL** → nombre `retail-db`, plan **Free**, región cercana (ej. Oregon/Ohio, la misma que usarás para la API).
Cuando esté lista copia la **Internal Database URL** (`postgresql://usuario:clave@dpg-xxxx-a/retail`).

## 2. API Django (Web Service con Docker)

Render → **New + → Web Service** → conecta el repo.

| Campo | Valor |
|---|---|
| Language / Runtime | **Docker** |
| Root Directory | `backend` |
| Dockerfile Path | `./Dockerfile` (se interpreta desde la Root Directory) |
| Instance Type | Free |
| Health Check Path | `/api/salud/` |

**Environment Variables** (aquí van los secretos; nunca en Git):

| Clave | Valor |
|---|---|
| `DEBUG` | `False` |
| `SECRET_KEY` | una cadena larga aleatoria (`python -c "import secrets; print(secrets.token_urlsafe(50))"`) |
| `DATABASE_URL` | la *Internal Database URL* del paso 1 |
| `DEMO_PASSWORD` | contraseña para los usuarios demo (ej. una frase larga) |
| `CORS_ALLOWED_ORIGINS` | (se completa en el paso 4) |
| `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_EMAIL`, `DJANGO_SUPERUSER_PASSWORD` | opcional, para entrar a `/admin` |

`ALLOWED_HOSTS` no hace falta: Render inyecta `RENDER_EXTERNAL_HOSTNAME` y `settings.py` lo agrega solo.

Al desplegar, el contenedor ejecuta `entrypoint.sh`: **migrate → cargar_semillas → (superusuario) → gunicorn**.
Revisa en *Logs* que aparezcan `Applying inventario...`, `Datos semilla cargados.` y `Listening at: http://0.0.0.0:10000`.

Prueba: abre `https://TU-API.onrender.com/api/salud/` → debe mostrar `{"estado":"ok","base_de_datos":"postgresql"}`.

## 3. Frontend React (Static Site)

Render → **New + → Static Site** → mismo repo.

| Campo | Valor |
|---|---|
| Root Directory | `frontend` |
| Build Command | `npm install && npm run build` |
| Publish Directory | `dist` |
| Env var `VITE_API_URL` | `https://TU-API.onrender.com` (sin `/` final) |

> `VITE_API_URL` se incrusta al compilar. Si la cambias, usa **Manual Deploy → Clear build cache & deploy**.

(Este paso, publicar el frontend en un hosting estático, corresponde a la **bonificación +5**; Vercel/Netlify también sirven.)

## 4. Conectar CORS

Con la URL del frontend (`https://retail-front.onrender.com`) vuelve a la API → Environment →
`CORS_ALLOWED_ORIGINS=https://retail-front.onrender.com` (con `https://`, sin `/` final) → *Save* (se redespliega solo).

## 5. Verificación (guarda las capturas)

```bash
python scripts/verificar_api.py https://TU-API.onrender.com --clave "TU_DEMO_PASSWORD" --md evidencia_api.md
```

Debe terminar en `30/30 comprobaciones correctas` y mostrar `postgresql`. Luego entra al frontend con `admin_demo` y haz el flujo completo.

## Cosas que pasan en el plan gratuito (avísale al docente si preguntan)

- La API se **duerme a los 15 min** sin tráfico y tarda ~1 min en despertar. **Abre `/api/salud/` 2–3 minutos antes de exponer.**
- La base gratuita **expira a los 30 días** (14 de gracia). Si la defensa es después, revisa que siga activa.
- No hay *Shell* en el plan gratuito: por eso las semillas se cargan en el arranque (`entrypoint.sh`).
- Los cambios hechos desde la app (stock, productos) persisten en PostgreSQL; el disco del contenedor, no.

## Problemas frecuentes

| Síntoma | Causa y solución |
|---|---|
| Logs: `ImproperlyConfigured: Falta ... SECRET_KEY / DATABASE_URL` | Falta la variable en Render → Environment. |
| `Bad Request (400)` al abrir la URL | `ALLOWED_HOSTS`: revisa que el dominio sea el de Render; agrega el dominio propio en `ALLOWED_HOSTS`. |
| En el navegador: *blocked by CORS policy* | `CORS_ALLOWED_ORIGINS` mal escrito (falta `https://`, sobra `/`) o aún no redesplegó. |
| El front llama a `localhost:8000` | `VITE_API_URL` no estaba definida al hacer el build → redeploy limpiando caché. |
| Login responde 401 con la clave correcta | `DEMO_PASSWORD` cambió pero las semillas ya existían: se re-aplica al reiniciar; revisa el log `Contraseña de usuarios demo actualizada.` |
| `exec ./entrypoint.sh: no such file` / `\r` | Saltos de línea de Windows; el Dockerfile ya los normaliza (`sed`). Verifica que `CMD` sea `["sh","entrypoint.sh"]`. |
| Admin sin estilos o login admin da 403 CSRF | Falta `collectstatic` (está en el Dockerfile) o `CSRF_TRUSTED_ORIGINS`; el host de Render se agrega solo. |

## Checklist de la Fase A (entrega en el Ambiente de Aprendizaje)

- [ ] ZIP con `backend/` (con `Dockerfile`) y `frontend/` **sin** `node_modules/`, `__pycache__/`, `.env`, `db.sqlite3`.
- [ ] `BITACORA_IA.md` en la raíz, completada con las interacciones **reales** del equipo.
- [ ] URLs: API (`/api/salud/`), frontend, repositorio Git.
- [ ] Credenciales de prueba para el docente (usuario `admin_demo` + `DEMO_PASSWORD`) en el documento de entrega.
- [ ] Subido **antes** de la hora de inicio de la clase.
