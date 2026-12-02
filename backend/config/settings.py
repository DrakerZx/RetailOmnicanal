"""
Configuración de Django para Retail Omnicanal (API REST).

Esta versión está preparada para PRODUCCIÓN en Render.com:
- Todos los secretos y parámetros sensibles se leen desde VARIABLES DE ENTORNO
  (nunca se escriben en el repositorio).
- La base de datos se configura con la variable DATABASE_URL (PostgreSQL / MySQL).
  SQLite solo se permite en desarrollo local (DEBUG=True).
- La autenticación de la API usa JWT (JSON Web Tokens).

Variables de entorno reconocidas:
    SECRET_KEY             Clave secreta de Django (obligatoria si DEBUG=False).
    DEBUG                  "True" para desarrollo; por defecto False (seguro).
    DATABASE_URL           URL de conexión, ej. postgres://usuario:clave@host:5432/bd
    ALLOWED_HOSTS          Hosts permitidos, separados por coma.
    CORS_ALLOWED_ORIGINS   Orígenes del frontend React, separados por coma.
    CSRF_TRUSTED_ORIGINS   Orígenes HTTPS confiables para el admin (opcional).
    RENDER_EXTERNAL_HOSTNAME  Lo inyecta Render automáticamente.
"""

import os
from datetime import timedelta
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured

# Carpeta raíz del proyecto (donde está manage.py).
BASE_DIR = Path(__file__).resolve().parent.parent

# Para desarrollo local: si existe un archivo .env se cargan sus variables.
# En Render no existe (se usan las variables del panel), por eso es opcional.
try:
    from dotenv import load_dotenv

    load_dotenv(BASE_DIR / ".env")
except ImportError:
    pass


# ---------------------------------------------------------------------------
# Funciones auxiliares para leer variables de entorno
# ---------------------------------------------------------------------------

def env_bool(nombre, por_defecto=False):
    """Lee una variable de entorno y la interpreta como booleano."""
    valor = os.environ.get(nombre)
    if valor is None:
        return por_defecto
    return valor.strip().lower() in ("1", "true", "yes", "si", "sí")


def env_lista(nombre):
    """Lee una variable de entorno con valores separados por coma y devuelve una lista."""
    valor = os.environ.get(nombre, "")
    return [item.strip() for item in valor.split(",") if item.strip()]


# ---------------------------------------------------------------------------
# Seguridad básica
# ---------------------------------------------------------------------------

# Por defecto DEBUG está APAGADO: así, si se olvida configurarlo, es seguro.
DEBUG = env_bool("DEBUG", False)

SECRET_KEY = os.environ.get("SECRET_KEY")
if not SECRET_KEY:
    if DEBUG:
        # Clave insegura permitida únicamente para desarrollo local.
        SECRET_KEY = "clave-insegura-solo-para-desarrollo-local"
    else:
        # En producción es obligatorio inyectar la clave desde el entorno.
        raise ImproperlyConfigured(
            "Falta la variable de entorno SECRET_KEY (obligatoria con DEBUG=False)."
        )

# Hosts permitidos: los definidos por variable + el host que Render inyecta solo.
ALLOWED_HOSTS = env_lista("ALLOWED_HOSTS")
if os.environ.get("RENDER_EXTERNAL_HOSTNAME"):
    ALLOWED_HOSTS.append(os.environ["RENDER_EXTERNAL_HOSTNAME"])
if DEBUG:
    ALLOWED_HOSTS += ["127.0.0.1", "localhost"]

# Orígenes HTTPS confiables (necesario para el login del /admin tras el proxy de Render).
CSRF_TRUSTED_ORIGINS = env_lista("CSRF_TRUSTED_ORIGINS")
if os.environ.get("RENDER_EXTERNAL_HOSTNAME"):
    CSRF_TRUSTED_ORIGINS.append(f"https://{os.environ['RENDER_EXTERNAL_HOSTNAME']}")


# ---------------------------------------------------------------------------
# Aplicaciones y middleware
# ---------------------------------------------------------------------------

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # Librerías de terceros
    "corsheaders",       # Permite que el frontend React (otro dominio) consuma la API
    "rest_framework",    # Django REST Framework

    # Aplicación propia
    "inventario",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # WhiteNoise sirve los archivos estáticos (admin) desde Gunicorn.
    "whitenoise.middleware.WhiteNoiseMiddleware",
    # CORS debe ir lo más arriba posible, antes de CommonMiddleware.
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"


# ---------------------------------------------------------------------------
# Base de datos (PostgreSQL / MySQL vía DATABASE_URL)
# ---------------------------------------------------------------------------

if os.environ.get("DATABASE_URL"):
    # dj_database_url convierte la URL en el diccionario DATABASES de Django.
    DATABASES = {
        "default": dj_database_url.config(conn_max_age=600),
    }
elif DEBUG:
    # Solo desarrollo local: SQLite como respaldo.
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }
else:
    # En producción SQLite está descartado: se exige una BD gestionada.
    raise ImproperlyConfigured(
        "Falta la variable de entorno DATABASE_URL (PostgreSQL o MySQL). "
        "SQLite no está permitido en producción."
    )


# ---------------------------------------------------------------------------
# Validación de contraseñas
# ---------------------------------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 8},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]


# ---------------------------------------------------------------------------
# Internacionalización
# ---------------------------------------------------------------------------

LANGUAGE_CODE = "es"
TIME_ZONE = "America/Santiago"
USE_I18N = True
USE_TZ = True


# ---------------------------------------------------------------------------
# Archivos estáticos (servidos con WhiteNoise)
# ---------------------------------------------------------------------------

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "/login/"
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/login/"


# ---------------------------------------------------------------------------
# CORS: qué frontends pueden llamar a la API
# ---------------------------------------------------------------------------

# En producción se define con la URL del frontend (ej. https://mi-front.onrender.com).
CORS_ALLOWED_ORIGINS = env_lista("CORS_ALLOWED_ORIGINS")
if DEBUG:
    # Puertos habituales de Vite y Create React App en desarrollo local.
    CORS_ALLOWED_ORIGINS += ["http://localhost:5173", "http://localhost:3000"]


# ---------------------------------------------------------------------------
# Django REST Framework + JWT
# ---------------------------------------------------------------------------

REST_FRAMEWORK = {
    # Primero se intenta autenticar con JWT (cabecera Authorization: Bearer <token>).
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    # Por defecto todo endpoint exige usuario autenticado.
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    # Convierte cualquier excepción no controlada en un JSON con código 500.
    "EXCEPTION_HANDLER": "inventario.exceptions.manejador_excepciones",
}

if not DEBUG:
    # En producción solo se responde JSON (se desactiva la API navegable de DRF).
    REST_FRAMEWORK["DEFAULT_RENDERER_CLASSES"] = [
        "rest_framework.renderers.JSONRenderer",
    ]

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=30),   # Token de acceso de corta vida
    "REFRESH_TOKEN_LIFETIME": timedelta(days=1),      # Token para renovar el acceso
    "AUTH_HEADER_TYPES": ("Bearer",),
}


# ---------------------------------------------------------------------------
# Cabeceras y cookies seguras
# ---------------------------------------------------------------------------

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"

SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_REFERRER_POLICY = "same-origin"

if not DEBUG:
    # Render termina el HTTPS en su proxy y reenvía este encabezado a Django.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
