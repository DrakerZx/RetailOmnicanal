# ---------------------------------------------------------------------------
# Imagen del backend Django (API REST) para Render.com
# ---------------------------------------------------------------------------
FROM python:3.13-slim

# No generar .pyc y mostrar los logs de inmediato en el panel de Render.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# 1) Primero solo las dependencias: Docker reutiliza esta capa si no cambian.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 2) Luego el código de la aplicación.
COPY . .

# Normaliza los saltos de línea del script (por si se editó en Windows).
RUN sed -i 's/\r$//' entrypoint.sh

# 3) Recolecta los archivos estáticos (admin) para que WhiteNoise los sirva.
#    Las variables son SOLO para esta instrucción: collectstatic no usa la BD.
RUN SECRET_KEY=clave-temporal-de-build \
    DATABASE_URL=postgres://usuario:clave@localhost:5432/build \
    python manage.py collectstatic --noinput

# 4) Seguridad: no ejecutar el servidor como root.
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

# Render inyecta la variable PORT; 10000 es el valor por defecto de Render.
EXPOSE 10000

# Migra, carga semillas y arranca Gunicorn (ver entrypoint.sh).
CMD ["sh", "entrypoint.sh"]
