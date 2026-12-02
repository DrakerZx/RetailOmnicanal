"""Rutas principales del proyecto."""

from django.contrib import admin
from django.urls import include, path


urlpatterns = [
    # Panel de administración de Django.
    path("admin/", admin.site.urls),
    # API REST consumida por el frontend React (/api/productos/, /api/reservas/...).
    path("api/", include("inventario.api_urls")),
    # Interfaz web original con plantillas (se conserva del proyecto base).
    path("", include("inventario.urls")),
    path("", include("django.contrib.auth.urls")),
]
