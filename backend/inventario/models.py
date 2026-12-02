from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal


class Producto(models.Model):
    """Artículo del catálogo de la tienda (se vende por sucursal)."""

    sku = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True)
    precio = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))]
    )
    stock = models.PositiveIntegerField(default=0)
    sucursal = models.CharField(max_length=100)
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.sku} - {self.nombre}"


class Reserva(models.Model):
    """
    Reserva de unidades de un producto hecha por un usuario.
    Relaciones 1:N: un Producto tiene muchas Reservas y un Usuario tiene muchas
    Reservas. on_delete=PROTECT impide borrar un producto/usuario con reservas.
    """

    producto = models.ForeignKey(
        Producto,
        on_delete=models.PROTECT,
        related_name="reservas"
    )
    usuario = models.ForeignKey(
        "auth.User",
        on_delete=models.PROTECT,
        related_name="reservas"
    )
    cantidad = models.PositiveIntegerField(default=1)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha"]

    def __str__(self):
        return f"{self.usuario.username} - {self.producto.nombre}"


class RegistroAuditoria(models.Model):
    """
    Bitácora de acciones relevantes (crear/editar/eliminar/reservar).
    Si el usuario se elimina, el registro se conserva (SET_NULL).
    """

    usuario = models.ForeignKey(
        "auth.User",
        on_delete=models.SET_NULL,
        null=True
    )
    accion = models.CharField(max_length=100)
    detalle = models.CharField(max_length=255)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha"]

    def __str__(self):
        return f"{self.usuario} - {self.accion}"
