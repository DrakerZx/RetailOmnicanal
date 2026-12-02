from rest_framework import serializers

from .models import Producto, RegistroAuditoria, Reserva


class ProductoSerializer(serializers.ModelSerializer):
    """
    Convierte Producto <-> JSON.
    Las validaciones del modelo (precio mínimo, SKU único, stock >= 0)
    se aplican automáticamente y generan un 400 si fallan.
    """

    class Meta:
        model = Producto
        fields = [
            "id",
            "sku",
            "nombre",
            "descripcion",
            "precio",
            "stock",
            "sucursal",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        # Estos campos los genera el servidor; el cliente no puede enviarlos.
        read_only_fields = ["id", "fecha_creacion", "fecha_actualizacion"]


class ReservaSerializer(serializers.ModelSerializer):
    """
    Convierte Reserva <-> JSON e incluye datos RELACIONADOS del producto y del
    usuario (sku, nombre, username) para que el frontend no tenga que hacer
    consultas adicionales.
    """

    # Campos de solo lectura tomados de las relaciones (ForeignKey).
    producto_sku = serializers.CharField(source="producto.sku", read_only=True)
    producto_nombre = serializers.CharField(source="producto.nombre", read_only=True)
    usuario = serializers.CharField(source="usuario.username", read_only=True)

    class Meta:
        model = Reserva
        fields = [
            "id",
            "producto",         # id del producto (se envía al crear la reserva)
            "producto_sku",
            "producto_nombre",
            "usuario",
            "cantidad",
            "fecha",
        ]
        read_only_fields = ["id", "usuario", "fecha"]
        # La cantidad por reserva debe estar entre 1 y 10 (misma regla de la web).
        extra_kwargs = {"cantidad": {"min_value": 1, "max_value": 10}}


class ReservaCantidadSerializer(serializers.Serializer):
    """Valida el cuerpo de un PATCH de reserva: solo se puede cambiar la cantidad."""

    cantidad = serializers.IntegerField(min_value=1, max_value=10)


class RegistroAuditoriaSerializer(serializers.ModelSerializer):
    """Representa un registro de auditoría (solo lectura) con el nombre de usuario."""

    usuario = serializers.SerializerMethodField()

    class Meta:
        model = RegistroAuditoria
        fields = ["id", "usuario", "accion", "detalle", "fecha"]
        read_only_fields = fields

    def get_usuario(self, obj):
        """El usuario puede ser NULL si fue eliminado (on_delete=SET_NULL)."""
        return obj.usuario.username if obj.usuario else None
