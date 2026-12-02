from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from . import api_views

app_name = "api"

urlpatterns = [
    # Estado del servicio (público): útil como health check de Render.
    path("salud/", api_views.api_salud, name="salud"),

    # Autenticación JWT: login (obtiene access + refresh) y renovación del access.
    path("auth/token/", TokenObtainPairView.as_view(), name="token_obtener"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token_refrescar"),
    path("auth/perfil/", api_views.api_perfil, name="perfil"),

    # CRUD de productos.
    path("productos/", api_views.api_productos, name="productos"),
    path(
        "productos/<int:pk>/",
        api_views.api_producto_detalle,
        name="producto_detalle",
    ),

    # Reservas (relación con productos y usuarios).
    path("reservas/", api_views.api_reservas, name="reservas"),
    path(
        "reservas/<int:pk>/",
        api_views.api_reserva_detalle,
        name="reserva_detalle",
    ),

    # Auditoría (solo lectura, administradores).
    path("auditoria/", api_views.api_auditoria, name="auditoria"),
]
