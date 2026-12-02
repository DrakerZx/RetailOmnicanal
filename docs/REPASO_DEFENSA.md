# Hoja de repaso — Diego Gutiérrez (mirar antes de entrar)

**Antes:** abrir `/api/salud/` (despierta la API) · pestañas listas (front con `admin_demo`, incógnito con `cliente_demo`, Render: Environment/Logs/BD, `Dockerfile`, `entrypoint.sh`, `settings.py`, `api_views.py`, bitácora) · cronómetro.

## Los 4 bloques (10 min)
1. **0:00–2:30 Demo:** crear (POST/201) → editar (PUT) → desactivar (PATCH) → reservar y ver bajar el stock → cambiar cantidad → cancelar → eliminar producto con reservas (409) → eliminar uno nuevo (204) → Auditoría.
2. **2:30–5:00 Render:** Docker + Root Directory `backend` → `Dockerfile` (deps primero, collectstatic, usuario no-root) → `entrypoint.sh` (migrate → semillas → gunicorn) → Environment sin mostrar valores → Logs → BD → `verificar_api.py` 30/30.
3. **5:00–7:30 IA:** `BITACORA_IA.md`: qué usé, hallazgos (DEBUG pisado, SQLite, sin JWT), límites de la IA, qué hice yo (43 pruebas OK).
4. **7:30–10:00 Lecciones + preguntas.**

## Una frase por archivo
- `settings.py`: todo sale de variables de entorno; sin `SECRET_KEY`/`DATABASE_URL` en producción no arranca; JWT, CORS y WhiteNoise configurados.
- `Dockerfile`: imagen Python, instala dependencias, recolecta estáticos, corre sin root, arranca con `entrypoint.sh`.
- `entrypoint.sh`: aplica migraciones, carga semillas si la BD está vacía y levanta Gunicorn.
- `models.py`: Producto, Reserva (FK a Producto y User, `PROTECT`), RegistroAuditoria (FK a User, `SET_NULL`).
- `serializers.py`: validan el JSON y lo convierten a/desde modelos.
- `api_views.py`: CRUD, roles, reservas con `transaction.atomic` + `select_for_update`, códigos HTTP.
- `exceptions.py`: errores no previstos → JSON 500.
- `cargar_semillas.py` + fixture: datos iniciales sin guardar contraseñas en Git.
- `client.js`: fetch + `Bearer` + renovación automática del token + mensajes de error.
- `App.jsx`: sesión (sessionStorage) y vistas. `ProductosView.jsx`: `useState`/`useEffect` + CRUD.

## Respuestas de bolsillo
- **PUT vs PATCH:** reemplaza todo vs cambia solo lo enviado.
- **400 vs 409:** petición inválida vs choca con el estado actual (sin stock, producto con reservas).
- **JWT:** token firmado, sin sesión en el servidor; `access` 30 min, `refresh` 1 día.
- **CORS:** el navegador solo deja llamar a la API desde orígenes autorizados.
- **`DEBUG=False`:** evita mostrar trazas y configuración.
- **Gunicorn vs `runserver`:** servidor de producción vs de desarrollo.
- **Sobreventa:** bloqueo de fila con `select_for_update` dentro de una transacción.
- **`VITE_API_URL`:** se incrusta al compilar; si cambia, recompilar.
- **Token en `sessionStorage`:** se borra al cerrar la pestaña; riesgo XSS; alternativa cookie `HttpOnly`.

## Si algo falla
API dormida → esperar 1 min con `/api/salud/` y explicar el Dockerfile · Render caído → mostrar `evidencia_api.md` y correr en local · CORS → mostrar `CORS_ALLOWED_ORIGINS`.

**Regla:** nunca "lo hizo la IA". Siempre "esto hace X porque Y".
