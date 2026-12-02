# BITÁCORA DE USO DE IA — Retail Omnicanal (TI3041 Programación Back End)

> **Cómo usar este documento:** las secciones 1 a 5 registran lo que ocurrió **realmente** en la sesión de trabajo con la IA
> del 2026-12-01. La sección 6 la completo yo con mis propias interacciones posteriores (despliegue, errores en Render,
> ajustes). Solo se anotan incidentes reales.

- **Autor (trabajo individual):** Diego Gutiérrez
- **Herramienta:** Claude (modelo configurado `claude-sonnet-5-5`), en un entorno con terminal, Python 3.13, Node 22 y Chromium.
- **Código base:** `RetailOmnicanal_API` (Django 6.1.1 + DRF) del proyecto previo, usado sin las mejoras de seguridad del otro ramo.

---

## 1. Transcripción de prompts

### Prompt 1 (único de esta sesión — transcrito tal cual)

> "Ayúdame a realizar las dos fases de esta evaluación. La aplicación es la misma que estoy ocupando para el otro ramo, pero como en este ramo dicha aplicación no ha sido actualizada, ocuparemos el código antiguo. De todas formas más que mejorar el código, esta evaluación es más de realizarle comprobaciones al código y presentarlo."

Adjuntos: la guía de evaluación (`EVALUACIÓN FINAL BE - FE.html`) y `RetailOmnicanal_API.zip`.

**Qué produjo la IA a partir de este prompt**

| Entregable | Archivos |
|---|---|
| Ajustes del backend para producción | `backend/config/settings.py`, `Dockerfile`, `entrypoint.sh`, `requirements.txt`, `.dockerignore`, `.env.example` |
| Autenticación JWT y nuevos endpoints | `backend/inventario/api_views.py`, `api_urls.py`, `serializers.py`, `exceptions.py` |
| Datos semilla | `backend/inventario/fixtures/datos_iniciales.json`, `management/commands/cargar_semillas.py` |
| Pruebas | `backend/inventario/test_api_jwt_reservas.py` (+1 línea cambiada en `tests.py`) |
| Frontend React | `frontend/` completo |
| Verificación y defensa | `scripts/verificar_api.py`, `docs/GUIA_DESPLIEGUE.md`, `docs/GUION_DEFENSA.md` |

---

## 2. Bitácora de errores, alucinaciones y limitaciones

### 2.1 Hallazgos de la IA sobre el código original (no son errores de la IA)

| # | Hallazgo en el código original | Riesgo | Corrección |
|---|---|---|---|
| H1 | `settings.py` fijaba `DEBUG = True` y `ALLOWED_HOSTS` al final, **pisando** la variable de entorno `DJANGO_DEBUG`; además `SECRET_KEY` aparecía dos veces. | En Render el sitio habría corrido con `DEBUG=True` y se expondrían trazas. | Una sola definición leída desde `DEBUG`, `SECRET_KEY`, `ALLOWED_HOSTS`; sin clave por defecto si `DEBUG=False`. |
| H2 | Base de datos fija en SQLite. | La pauta la descarta para el despliegue final; además el disco de Render es efímero. | `DATABASE_URL` + `dj-database-url` + `psycopg2-binary`; en producción sin `DATABASE_URL` el proyecto no arranca. |
| H3 | La API solo aceptaba sesión de Django (cookies + CSRF). | Un frontend en otro dominio no puede autenticarse así. | JWT con `djangorestframework-simplejwt` + CORS. |
| H4 | La API solo exponía `productos`; no había endpoints de `Reserva` ni `RegistroAuditoria`. | El front no podía "listar datos relacionados". | Se agregaron `/api/reservas/` y `/api/auditoria/` reutilizando la lógica de stock de las vistas web. |
| H5 | Un error inesperado devolvía una página HTML 500. | La pauta pide JSON y códigos formales. | `inventario/exceptions.py` (manejador de excepciones de DRF). |
| H6 | No existían fixtures. | La pauta exige datos semilla. | Fixture JSON + comando `cargar_semillas` (solo carga si la BD está vacía). |
| H7 | `Reserva.producto` usa `on_delete=PROTECT`; el endpoint ya respondía 409. | — (ya estaba bien) | Se conservó y se cubrió con una prueba. |

### 2.2 Errores y limitaciones de la propia IA durante la sesión

| # | Qué pasó | Cómo se detectó | Resolución |
|---|---|---|---|
| E1 | **No pudo ejecutar el backend Django.** El entorno de la IA no tenía Django/DRF y no permitía instalar paquetes. | `ModuleNotFoundError: No module named 'django'`. | Se limitó a `py_compile` de todos los `.py`, validación del fixture contra los campos de `models.py` y revisión manual. Las pruebas del backend las ejecuté yo después en mi equipo (ver E2 y 2.3). |
| E2 | **Compatibilidad sin confirmar:** `djangorestframework-simplejwt` y `psycopg2-binary` con Django 6.1.1. Las búsquedas web no mostraron la tabla de compatibilidad. | No hubo confirmación en las fuentes consultadas. | Se dejaron sin fijar versión. **Verificado el 2026-12-01 en mi equipo:** `pip install -r requirements.txt` instaló Django 6.1.1, djangorestframework 3.18.3, simplejwt 5.5.1 y psycopg2-binary 2.9.13 sin conflictos; `manage.py check` → *no issues*. |
| E3 | Primera ejecución de la prueba de navegador: falso fallo "DELETE elimina producto". | El texto `NUE-001` también aparecía en el aviso verde de confirmación. | El error estaba en el selector de la prueba; se cambió a buscar la fila de la tabla. |
| E4 | Falso fallo de la prueba de renovación de token. | La API simulada que usó la IA no implementaba `/api/auth/token/refresh/`. | Se agregó el endpoint al simulador; la prueba pasó. (El cliente `client.js` estaba correcto.) |
| E5 | **Defecto visual real** en la interfaz. | Captura de pantalla: los avisos (toasts) tapaban el usuario y el botón "Salir"; en móvil el SKU se partía en dos líneas. | `top: 76px` en `.alertas` y `white-space: nowrap` en `code` de tablas. |

### 2.3 Lo que sí se verificó (y con qué)

- **Frontend:** compilado con esbuild + React 19 y probado en Chromium (Playwright) contra una **API simulada** que replica rutas, roles y códigos HTTP: 26/26 comprobaciones (login, CRUD, reservas, validaciones, 409, token vencido→refresh, vista móvil). *No contra el backend real.*
- **Script `verificar_api.py`:** 30/30 contra esa misma API simulada (valida el script, no el backend).
- **Backend (IA):** solo sintaxis y coherencia fixture↔modelos (ver E1).
- **Backend (ejecutado por mí, 2026-12-01):** `python manage.py test inventario -v 2` → **43 pruebas, todas OK**; `manage.py check` sin problemas.

---

## 3. Refactorización aplicada (IA vs. solución final)

**Configuración de seguridad — original**
```python
DEBUG = True
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "django-dev-key-solo-para-desarrollo")
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}
```
**Final**
```python
DEBUG = env_bool("DEBUG", False)                      # seguro por defecto
SECRET_KEY = os.environ.get("SECRET_KEY")             # obligatoria si DEBUG=False
DATABASES = {"default": dj_database_url.config(conn_max_age=600)}   # lee DATABASE_URL
```

**Respuesta ante errores — original:** excepción no controlada → HTML 500.
**Final:** `manejador_excepciones` registra el error y responde `{"detail": "Error interno del servidor."}` con 500.

**Autenticación de la API — original:** sesión + CSRF; prueba esperaba `403` sin autenticar.
**Final:** `JWTAuthentication` primero; sin token ahora es `401` (semánticamente correcto) y la prueba se actualizó.

Decisión consciente: **no** se rediseñó la lógica de negocio (roles, stock, auditoría); se conservó la del proyecto original, como pedí ("más que mejorar el código, comprobarlo y presentarlo").
Se quitó la configuración `MAILERS` (no se envían correos en este proyecto).

---

## 4. Justificación de arquitectura y flujo de datos

- **SPA desacoplada + API REST:** el frontend (React) y el backend (Django) se despliegan y escalan por separado y se comunican solo por JSON sobre HTTPS.
- **JWT:** el servidor no guarda sesión; el cliente envía `Authorization: Bearer <access>`. El `access` dura 30 min; el `refresh`, 1 día. El cliente renueva solo ante un 401.
- **PostgreSQL en Render:** base gestionada (el disco del contenedor es efímero). `DATABASE_URL` mantiene la configuración fuera del código.
- **Docker + Gunicorn:** mismo entorno en local y producción; Gunicorn es un servidor WSGI de producción (`runserver` no lo es). `entrypoint.sh` aplica migraciones y semillas en cada arranque porque el plan gratuito no tiene shell.
- **WhiteNoise:** sirve los estáticos del admin sin Nginx.
- **CORS (`django-cors-headers`):** el navegador solo permite que el frontend llame a la API si el origen está en `CORS_ALLOWED_ORIGINS`.
- **Integridad:** `select_for_update` + `transaction.atomic` evitan sobreventa al reservar; `PROTECT` impide borrar productos con reservas.

Flujo: `Login.jsx → POST /api/auth/token/ → JWT → sessionStorage → client.js agrega Bearer → vistas (useEffect + fetch) → Django valida rol → ORM → PostgreSQL → JSON → setState → re-render`.

---

## 5. Aprendizajes (borrador para mi defensa — a reformular con mis palabras)

1. La IA acelera el armado, pero **no ejecutó** el backend: sin pruebas reales, el código es una hipótesis. Yo ejecuté las 43 pruebas y pasaron.
2. Un `DEBUG = True` escrito más abajo en el archivo anula toda la configuración por variables de entorno.
3. Una prueba que falla puede estar mal escrita (E3, E4): hay que depurar la prueba antes de culpar al código.

---

## 6. Mis interacciones y pruebas posteriores (COMPLETAR)

Registro aquí, con fecha y hora, **cada** prompt adicional que use y su resultado.

| Fecha/hora | Prompt (texto exacto) | Qué respondió la IA | ¿Funcionó? Error real observado | Cómo lo diagnostiqué y corregí |
|---|---|---|---|---|
| 2026-12-01 | Consultas sobre el estado del repo en GitHub y el paso a paso de despliegue | Indicó reemplazar el contenido antiguo del repo (código sin Dockerfile ni frontend) por el proyecto nuevo y entregó la guía de despliegue | Sí: repo actualizado con `backend/`, `frontend/`, `docs/`, `scripts/` | — |
| | | | | |

A anotar **solo si ocurre**: errores en los logs de Render, problemas de CORS, de variables de entorno, de versiones.
