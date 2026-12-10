#!/bin/sh
# Script de arranque del contenedor (se ejecuta cada vez que Render inicia el servicio).
set -e

echo ">> Aplicando migraciones..."
python manage.py migrate --noinput

echo ">> Cargando datos semilla (solo si la base de datos está vacía)..."
python manage.py cargar_semillas

# Superusuario opcional para entrar a /admin (se define con variables de entorno).
if [ -n "$DJANGO_SUPERUSER_USERNAME" ] && [ -n "$DJANGO_SUPERUSER_PASSWORD" ] && [ -n "$DJANGO_SUPERUSER_EMAIL" ]; then
  echo ">> Creando superusuario (si no existe)..."
  python manage.py createsuperuser --noinput || echo "   (el superusuario ya existe)"
fi

echo ">> Iniciando Gunicorn en el puerto ${PORT:-10000}..."
exec gunicorn config.wsgi:application \
  --bind "0.0.0.0:${PORT:-10000}" \
  --workers "${WEB_CONCURRENCY:-2}" \
  --access-logfile -
