from django.contrib import admin
from .models import Producto, Reserva, RegistroAuditoria


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = (
        "sku",
        "nombre",
        "precio",
        "stock",
        "sucursal",
        "activo",
    )

    search_fields = ("sku", "nombre")
    list_filter = ("activo", "sucursal")


@admin.register(Reserva)
class ReservaAdmin(admin.ModelAdmin):
    list_display = (
        "producto",
        "usuario",
        "cantidad",
        "fecha",
    )

    search_fields = (
        "producto__nombre",
        "usuario__username",
    )

    readonly_fields = (
        "producto",
        "usuario",
        "cantidad",
        "fecha",
    )


@admin.register(RegistroAuditoria)
class RegistroAuditoriaAdmin(admin.ModelAdmin):
    list_display = (
        "usuario",
        "accion",
        "detalle",
        "fecha",
    )

    search_fields = (
        "usuario__username",
        "accion",
        "detalle",
    )

    readonly_fields = (
        "usuario",
        "accion",
        "detalle",
        "fecha",
    )