# Guion de defensa técnica (7–10 min) — Retail Omnicanal

> ⚠️ **Pregunta al docente antes:** la guía dice "mínimo 7, máximo 10 minutos" y además, en la sección 5, asigna los minutos 7:00–10:00 a "Preguntas individuales". No queda claro si las preguntas van **dentro** o **después** de los 10 min. Este guion está armado **dentro de los 10 min** (peor caso) y deja el cierre corto.

## Antes de entrar (T−10 min)

- [ ] Abrir `https://TU-API.onrender.com/api/salud/` **ahora** (despierta la API; tarda ~1 min). Debe decir `"base_de_datos":"postgresql"`.
- [ ] Pestañas listas: (1) Frontend, ya con sesión de `admin_demo` · (2) Panel de Render: servicio API, *Environment*, *Logs* · (3) Panel de la base de datos · (4) Editor con `Dockerfile`, `entrypoint.sh`, `settings.py`, `api_views.py` · (5) `BITACORA_IA.md`.
- [ ] Una segunda ventana de incógnito con el login de `cliente_demo` (evita perder tiempo cerrando sesión).
- [ ] Terminal con la salida de `verificar_api.py` (30/30) y de `manage.py test` ya ejecutadas.
- [ ] Cronómetro visible. Presentación individual: hablo yo en los cuatro bloques.

## Bloque 1 — Introducción y demo en vivo (0:00 – 2:30)

**Decir (20 s):** "Retail Omnicanal gestiona productos, reservas con control de stock y auditoría. Es una SPA React que consume una API Django REST con JWT, sobre PostgreSQL, desplegada en Render. Hay tres modelos relacionados: Producto 1:N Reserva N:1 Usuario, y RegistroAuditoria."

**Mostrar (2 min), siempre en este orden:**
1. Frontend como **admin_demo** → *Nuevo producto* → enviar vacío (validación) → crear uno válido (**POST → 201**).
2. *Editar* (**PUT**) → *Desactivar* (**PATCH**).
3. Ventana de incógnito, **cliente_demo** → *Reservar* 2 unidades → el stock baja → *Mis reservas* → *Cambiar cantidad* (PATCH) → *Cancelar* (DELETE, stock vuelve).
4. Admin → intentar eliminar `MON-024` (tiene reservas) → mensaje **409**; eliminar el producto recién creado (**DELETE → 204**).
5. Pestaña *Auditoría*: aparecen las acciones. Decir: "cada operación quedó en PostgreSQL".

> Si algo tarda, decir "el plan gratuito de Render se duerme; ya está despierto" y seguir.

## Bloque 2 — Despliegue en la nube (2:30 – 5:00)

1. **Render → servicio API** (20 s): "Web Service con runtime Docker, Root Directory `backend`."
2. **`Dockerfile`** (50 s): imagen `python:3.13-slim` → instala `requirements.txt` primero (cache de capas) → copia el código → `collectstatic` (con variables solo para esa instrucción) → usuario no-root → `CMD sh entrypoint.sh`.
3. **`entrypoint.sh`** (30 s): `migrate` → `cargar_semillas` (solo si la BD está vacía) → `gunicorn`. "Lo hacemos al arrancar porque el plan gratuito no tiene shell."
4. **Environment** (30 s): mostrar las claves **sin revelar valores**: `DEBUG=False`, `SECRET_KEY`, `DATABASE_URL` (enlazada a la BD), `CORS_ALLOWED_ORIGINS`, `DEMO_PASSWORD`. "No hay secretos en el repositorio; `settings.py` se niega a arrancar sin ellos."
5. **Logs** (10 s): línea `Listening at...` y `Datos semilla cargados.`
6. **Panel de la BD** (10 s): PostgreSQL gestionado, conexión interna.
7. Terminal: `verificar_api.py` → "30/30 contra la API real, incluye el motor `postgresql`".

## Bloque 3 — Auditoría de IA y errores (5:00 – 7:30)

Mostrar `BITACORA_IA.md` y explicar **con mis palabras**:
- Herramienta usada y para qué (armado del Dockerfile, JWT, componentes React, pruebas).
- **Hallazgos reales** (sección 2.1): `DEBUG = True` escrito al final de `settings.py` anulaba la variable de entorno; SQLite; API sin JWT.
- **Errores/limitaciones de la IA** (sección 2.2): no pudo ejecutar el backend; compatibilidad de versiones sin confirmar; falsos fallos en sus propias pruebas; defecto visual detectado con una captura.
- **Qué hice yo:** ejecuté `manage.py test` (43 pruebas OK) y `manage.py check`; revisé el backend y el frontend; desplegué en Render; corregí ______ (completar con **mi** caso real del punto 6 de la bitácora, solo si ocurrió).

> ❗ No decir "esto lo generó la IA" ante una pregunta de código. Decir qué hace y por qué (ver preguntas abajo). La pauta rebaja o anula el puntaje si no puedo explicarlo.

## Bloque 4 — Lecciones y preguntas (7:30 – 10:00)

**Lecciones (30 s):** (1) las variables de entorno no sirven si el código las pisa; (2) probar con la BD real, no solo SQLite; (3) la IA acelera pero hay que ejecutar y verificar; (4) CORS y `VITE_API_URL` se configuran en dos lados y se incrustan al compilar.
Luego: preguntas del docente.

## Plan B

| Falla | Qué hacer |
|---|---|
| La API no responde (dormida) | Esperar 1 min con `/api/salud/`; mientras, explicar el Dockerfile. |
| Render caído / sin internet | Mostrar la captura de `verificar_api.py` (`evidencia_api.md`) y correr local (`runserver` + `npm run dev`). |
| Error CORS | Mostrar `CORS_ALLOWED_ORIGINS` en Render y explicar qué hace; corregir y redesplegar. |
| Olvido el login | Usuarios: `admin_demo`, `operador_demo`, `cliente_demo` + `DEMO_PASSWORD`. |

---

## Mapa de la pauta: dónde está cada indicador

| Criterio (20 pts c/u) | Evidencia | Dónde verla / cómo demostrarla |
|---|---|---|
| **01 Modelado ORM y semillas** | 3 modelos propios: `Producto`, `Reserva` (FK→Producto y FK→User, `PROTECT`), `RegistroAuditoria` (FK→User, `SET_NULL`); migraciones `0001–0003`; fixture JSON | `backend/inventario/models.py`, `migrations/`, `fixtures/datos_iniciales.json` (3 grupos, 4 usuarios, 10 productos, 5 reservas, 5 auditorías), comando `cargar_semillas`. Prueba: `DatosSemillaTests`. |
| **02 Endpoints y HTTP** | GET lista/id, POST, PUT/PATCH, DELETE; JSON; 200/201/400/404/500 (+204, 401, 403, 409) | `api_views.py`, `api_urls.py`, `serializers.py`, `exceptions.py`. Prueba: `CodigosHTTPProductosTests`; `verificar_api.py`. |
| **03 Persistencia, Docker, Render** | PostgreSQL vía `DATABASE_URL`; `Dockerfile` + Gunicorn; despliegue Render; secretos por variables | `settings.py`, `Dockerfile`, `entrypoint.sh`, panel de Render. `/api/salud/` informa `postgresql`. |
| **04 Frontend React** | SPA modular, `fetch`, hooks, CRUD con formularios validados, spinner/alertas/confirmaciones | `frontend/src/components/*`, `api/client.js`, `App.jsx`. |
| **05 Entrega, bitácora, presentación** | Carga en plataforma, `BITACORA_IA.md`, comentarios en español, dominio individual | Este guion + `BITACORA_IA.md`. |
| **Bonus JWT (+10)** | Login con `simplejwt`, token en `sessionStorage`, `Authorization: Bearer`, endpoints privados | `settings.py` (`REST_FRAMEWORK`, `SIMPLE_JWT`), `api_urls.py`, `Login.jsx`, `client.js`. Prueba: `AutenticacionJWTTests`. |
| **Bonus SaaS (+5)** | Frontend como Static Site en Render | Guía, paso 3. |

> Nota de transparencia: el 3er modelo (`RegistroAuditoria`) se relaciona solo con `User`, no con `Producto`/`Reserva`. Si el docente pregunta por "tres modelos relacionados", la cadena es Producto ⟵ Reserva ⟶ User ⟵ RegistroAuditoria.

---

## Banco de preguntas probables (responder con mis palabras)

**Back End / Django**
1. **¿Diferencia entre PUT y PATCH?** PUT reemplaza el recurso y exige todos los campos; PATCH cambia solo los enviados (`partial=True` en `ProductoSerializer`). En el front usamos PUT para editar y PATCH para activar/desactivar.
2. **¿Para qué sirve el serializer?** Valida el JSON entrante (precio ≥ 0.01, SKU único, stock ≥ 0) y convierte modelos a JSON. Si falla → 400 con el detalle por campo.
3. **¿Por qué 409 y no 400?** 400 = la petición está mal formada; 409 = es válida pero choca con el estado actual (stock insuficiente, producto con reservas).
4. **¿Qué hace `on_delete=PROTECT`?** Impide borrar un producto/usuario con reservas; Django lanza `ProtectedError` y lo convertimos en 409.
5. **¿Cómo evitan la sobreventa?** `transaction.atomic()` + `select_for_update()` bloquea la fila del producto mientras se descuenta el stock; dos reservas simultáneas no pueden leer el mismo stock.
6. **¿Qué hace `manejador_excepciones`?** Atrapa errores no previstos, los registra en el log y responde JSON 500 en vez de HTML.
7. **¿Qué son las fixtures y por qué `cargar_semillas` revisa si hay productos?** Son datos iniciales en JSON (`loaddata`). Se cargan solo si la tabla está vacía para no reiniciar el stock real en cada reinicio de Render.
8. **¿Por qué los usuarios del fixture tienen contraseña `"!"`?** Para no guardar contraseñas en Git; el comando les asigna `DEMO_PASSWORD` con `set_password` (guarda el hash).
9. **¿Cómo se controlan los roles?** Grupos `Administrador`, `Operador`, `Cliente`; funciones `es_administrador` / `puede_gestionar_productos` en `api_views.py`; 403 si no corresponde.
10. **¿Qué hace `/api/salud/`?** Comprueba la conexión a la BD y devuelve el motor (`connection.vendor`); Render lo usa como health check.

**JWT / seguridad**
11. **¿Qué es un JWT?** Token firmado con la `SECRET_KEY` que contiene el usuario y la expiración; el servidor no guarda sesión. Va en `Authorization: Bearer`.
12. **¿Por qué dos tokens?** `access` (30 min) limita el daño si se filtra; `refresh` (1 día) permite pedir otro sin volver a loguear. `client.js` lo hace solo al recibir 401.
13. **¿Dónde guardan el token y qué riesgo tiene?** En `sessionStorage` (se borra al cerrar la pestaña). Cualquier XSS podría leerlo; la alternativa es cookie `HttpOnly`, que exige manejar CSRF.
14. **¿Qué es CORS?** Regla del navegador: una página de un origen solo puede llamar a otro origen si ese servidor lo autoriza. `CORS_ALLOWED_ORIGINS` lista el frontend permitido.
15. **¿Por qué `DEBUG=False` en producción?** Con `True` se muestran trazas, variables y configuración ante un error.
16. **¿Qué pasa si falta `SECRET_KEY`?** `settings.py` lanza `ImproperlyConfigured` y no arranca (a propósito).

**Docker / Render**
17. **¿Por qué copian `requirements.txt` antes del código?** Para reutilizar la capa de dependencias: si solo cambia el código no se reinstala todo.
18. **¿Por qué Gunicorn y no `runserver`?** `runserver` es para desarrollo (un proceso, sin endurecer). Gunicorn es un servidor WSGI de producción con varios workers.
19. **¿Qué es `DATABASE_URL`?** Una URL con motor, usuario, clave, host y base; `dj_database_url` la convierte en el `DATABASES` de Django.
20. **¿Por qué `collectstatic` y WhiteNoise?** Con `DEBUG=False` Django no sirve estáticos; WhiteNoise los entrega desde Gunicorn.
21. **¿Por qué corre como `appuser`?** Principio de mínimo privilegio: si comprometen el proceso, no es root.
22. **¿Por qué la primera petición tarda?** El plan gratuito duerme el servicio tras 15 min sin tráfico (~1 min en despertar).

**React**
23. **¿Qué hace `useEffect(() => { cargar(); }, [cargar])`?** Se ejecuta al montar la vista y llama a la API; el arreglo de dependencias evita repetirlo en cada render.
24. **¿Por qué `useState`?** Guarda datos que, al cambiar, hacen re-renderizar: productos, `cargando`, `error`, qué modal está abierto.
25. **¿Cómo muestran carga y errores?** Estados `cargando` (spinner), `error` (mensaje con *Reintentar*) y alertas verdes/rojas tras cada operación.
26. **¿Qué valida el front y qué el back?** El front da respuesta rápida (campos vacíos, precio > 0); el back **siempre** vuelve a validar, porque el cliente se puede saltar.
27. **¿Por qué `VITE_API_URL` y por qué hay que recompilar si cambia?** Vite la reemplaza por su valor al construir; el resultado es HTML/JS estático.

**IA**
28. **¿Qué error cometió la IA y cómo lo detecté?** Los de la bitácora (2.2) **y los míos reales**.
29. **¿Qué cambiarían de lo que sugirió la IA?** Ej.: versiones sin fijar en `requirements.txt` (reproducibilidad), token en `sessionStorage` vs cookie, tests contra PostgreSQL real.
