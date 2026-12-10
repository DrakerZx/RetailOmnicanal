# Retail Omnicanal — Backend (Django REST + JWT)

## Ejecución local

```bash
cd backend
python -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                  # Windows: copy .env.example .env
python manage.py migrate
python manage.py cargar_semillas                      # usa DEMO_PASSWORD del .env
python manage.py runserver
```

> Sin `.env` (o sin `DEBUG=True`) el proyecto **se niega a arrancar** a propósito: en modo producción exige `SECRET_KEY` y `DATABASE_URL`.

## Pruebas

```bash
python manage.py check
python manage.py test inventario -v 2
```

Cubren: JWT (login, token falso, refresh), CRUD de productos, reservas con stock, permisos por rol,
códigos 200/201/204/400/401/403/404/409/500 y la carga de datos semilla.

## Endpoints

Todos exigen `Authorization: Bearer <access>` salvo `salud` y `auth/token`.

| Método | URL | Acción | Rol |
|---|---|---|---|
| GET | `/api/salud/` | Estado + motor de BD (público) | — |
| POST | `/api/auth/token/` | Login → `access` y `refresh` | — |
| POST | `/api/auth/token/refresh/` | Renueva `access` | — |
| GET | `/api/auth/perfil/` | Usuario, rol y permisos | autenticado |
| GET / POST | `/api/productos/` | Listar / crear | todos / Admin, Operador |
| GET / PUT / PATCH | `/api/productos/<id>/` | Consultar / reemplazar / parcial | todos / Admin, Operador |
| DELETE | `/api/productos/<id>/` | Eliminar (409 si tiene reservas) | Administrador |
| GET / POST | `/api/reservas/` | Listar (Cliente: las suyas; Admin/Operador: todas) / reservar y descontar stock | autenticado |
| GET / PATCH / DELETE | `/api/reservas/<id>/` | Consultar / cambiar cantidad / cancelar y devolver stock | dueño (GET también Admin/Operador) |
| GET | `/api/auditoria/` | Últimos 50 registros | Administrador |

## Códigos HTTP

`200` OK · `201` creado · `204` eliminado · `400` datos inválidos · `401` sin token / token inválido ·
`403` rol insuficiente · `404` no existe · `409` conflicto (stock insuficiente, producto con reservas) · `500` error interno (JSON).

## Variables de entorno

| Variable | Uso |
|---|---|
| `SECRET_KEY` | Clave de Django (obligatoria con `DEBUG=False`) |
| `DEBUG` | `False` en producción |
| `DATABASE_URL` | Conexión PostgreSQL (obligatoria con `DEBUG=False`) |
| `ALLOWED_HOSTS` | Hosts extra, separados por coma (Render agrega el suyo solo) |
| `CORS_ALLOWED_ORIGINS` | URL del frontend, con `https://` y sin `/` final |
| `DEMO_PASSWORD` | Contraseña que se asigna a los usuarios demo al cargar semillas |
| `DJANGO_SUPERUSER_USERNAME/_PASSWORD/_EMAIL` | (Opcional) crea un superusuario para `/admin` |

## Usuarios semilla

`admin_demo` (Administrador), `operador_demo` (Operador), `cliente_demo` y `cliente_demo2` (Cliente) — todos con la contraseña `DEMO_PASSWORD`.
