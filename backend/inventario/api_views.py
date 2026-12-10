"""
Vistas de la API REST de Retail Omnicanal.

Códigos HTTP utilizados:
    200 OK            Consulta o actualización exitosa.
    201 Created       Recurso creado.
    204 No Content    Recurso eliminado.
    400 Bad Request   Datos inválidos (falló la validación).
    401 Unauthorized  Falta el token JWT o es inválido/expirado.
    403 Forbidden     El usuario no tiene el rol necesario.
    404 Not Found     El recurso no existe.
    409 Conflict      La operación choca con el estado actual (stock, reservas...).
    500 Internal      Error inesperado (lo genera inventario/exceptions.py).
"""

from django.db import connection, transaction
from django.db.models import ProtectedError
from django.db.utils import OperationalError
from django.http import Http404
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
)
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .models import Producto, RegistroAuditoria, Reserva
from .serializers import (
    ProductoSerializer,
    RegistroAuditoriaSerializer,
    ReservaCantidadSerializer,
    ReservaSerializer,
)


# ---------------------------------------------------------------------------
# Funciones de apoyo para los roles
# ---------------------------------------------------------------------------

def es_administrador(usuario):
    """True si el usuario es superusuario o pertenece al grupo 'Administrador'."""
    return usuario.is_superuser or usuario.groups.filter(
        name="Administrador"
    ).exists()


def puede_gestionar_productos(usuario):
    """True si el usuario es Administrador u Operador."""
    return es_administrador(usuario) or usuario.groups.filter(
        name="Operador"
    ).exists()


def nombre_de_rol(usuario):
    """Devuelve el nombre del rol principal del usuario (para mostrarlo en React)."""
    if es_administrador(usuario):
        return "Administrador"
    if puede_gestionar_productos(usuario):
        return "Operador"
    return "Cliente"


# ---------------------------------------------------------------------------
# Salud del servicio y perfil
# ---------------------------------------------------------------------------

@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def api_salud(request):
    """
    GET /api/salud/  (público)
    Verifica que la API responde y que hay conexión con la base de datos.
    Informa el motor en uso (postgresql, mysql...). Sirve como health check de Render.
    """
    try:
        connection.ensure_connection()
    except OperationalError:
        return Response(
            {"estado": "error", "base_de_datos": "sin conexión"},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    return Response({"estado": "ok", "base_de_datos": connection.vendor})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def api_perfil(request):
    """
    GET /api/auth/perfil/
    Devuelve quién es el usuario del token y qué puede hacer; el frontend lo usa
    para mostrar u ocultar botones según el rol.
    """
    usuario = request.user
    return Response(
        {
            "username": usuario.username,
            "rol": nombre_de_rol(usuario),
            "puede_gestionar": puede_gestionar_productos(usuario),
            "puede_eliminar": es_administrador(usuario),
        }
    )


# ---------------------------------------------------------------------------
# Productos (CRUD)
# ---------------------------------------------------------------------------

@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def api_productos(request):
    """
    GET: lista productos.
    POST: crea un producto (Administrador u Operador).
    """
    if request.method == "GET":
        productos = Producto.objects.all().order_by("nombre")
        serializer = ProductoSerializer(productos, many=True)
        return Response(serializer.data)

    # POST: solo roles con permiso de gestión.
    if not puede_gestionar_productos(request.user):
        return Response(
            {"detail": "No tienes permisos para crear productos."},
            status=status.HTTP_403_FORBIDDEN,
        )

    serializer = ProductoSerializer(data=request.data)
    if serializer.is_valid():
        producto = serializer.save()
        # Se deja constancia en la tabla de auditoría.
        RegistroAuditoria.objects.create(
            usuario=request.user,
            accion="API_CREAR_PRODUCTO",
            detalle=f"Producto creado mediante API: {producto.sku}",
        )
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["GET", "PUT", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def api_producto_detalle(request, pk):
    """
    GET: consulta un producto.
    PUT/PATCH: actualiza un producto (Administrador u Operador).
    DELETE: elimina un producto (solo Administrador).
    """
    # Si el id no existe, get_object_or_404 provoca un 404 en JSON.
    producto = get_object_or_404(Producto, pk=pk)

    if request.method == "GET":
        return Response(ProductoSerializer(producto).data)

    if request.method in ("PUT", "PATCH"):
        if not puede_gestionar_productos(request.user):
            return Response(
                {"detail": "No tienes permisos para modificar productos."},
                status=status.HTTP_403_FORBIDDEN,
            )

        # PUT exige todos los campos; PATCH acepta cambios parciales.
        serializer = ProductoSerializer(
            producto,
            data=request.data,
            partial=(request.method == "PATCH"),
        )
        if serializer.is_valid():
            producto = serializer.save()
            RegistroAuditoria.objects.create(
                usuario=request.user,
                accion="API_EDITAR_PRODUCTO",
                detalle=f"Producto editado mediante API: {producto.sku}",
            )
            return Response(serializer.data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    # DELETE: solo Administrador.
    if not es_administrador(request.user):
        return Response(
            {"detail": "Solo un Administrador puede eliminar productos."},
            status=status.HTTP_403_FORBIDDEN,
        )

    sku = producto.sku
    try:
        # La eliminación y la auditoría se confirman juntas o no se confirma nada.
        with transaction.atomic():
            producto.delete()
            RegistroAuditoria.objects.create(
                usuario=request.user,
                accion="API_ELIMINAR_PRODUCTO",
                detalle=f"Producto eliminado mediante API: {sku}",
            )
    except ProtectedError:
        # Reserva.producto usa on_delete=PROTECT: no se borra si tiene reservas.
        return Response(
            {
                "detail": (
                    "No se puede eliminar el producto porque tiene "
                    "reservas asociadas."
                )
            },
            status=status.HTTP_409_CONFLICT,
        )

    return Response(status=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------------
# Reservas (relación Producto 1:N Reserva N:1 Usuario)
# ---------------------------------------------------------------------------

@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def api_reservas(request):
    """
    GET: lista reservas. Un Cliente ve solo las suyas; Administrador y Operador
         ven todas.
    POST: crea una reserva del usuario autenticado y DESCUENTA el stock.
    """
    if request.method == "GET":
        # select_related evita consultas extra al leer producto y usuario.
        reservas = Reserva.objects.select_related("producto", "usuario")
        if not puede_gestionar_productos(request.user):
            reservas = reservas.filter(usuario=request.user)
        return Response(ReservaSerializer(reservas, many=True).data)

    serializer = ReservaSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    producto_id = serializer.validated_data["producto"].pk
    cantidad = serializer.validated_data.get("cantidad", 1)

    # Transacción: descontar stock, crear reserva y auditar son una sola unidad.
    with transaction.atomic():
        # select_for_update bloquea la fila para evitar sobreventa concurrente.
        producto = Producto.objects.select_for_update().get(pk=producto_id)

        if not producto.activo:
            return Response(
                {"detail": "Este producto no está disponible."},
                status=status.HTTP_409_CONFLICT,
            )
        if producto.stock < cantidad:
            return Response(
                {"detail": "No hay stock suficiente para la cantidad pedida."},
                status=status.HTTP_409_CONFLICT,
            )

        producto.stock -= cantidad
        producto.save(update_fields=["stock"])

        reserva = Reserva.objects.create(
            producto=producto,
            usuario=request.user,
            cantidad=cantidad,
        )
        RegistroAuditoria.objects.create(
            usuario=request.user,
            accion="API_RESERVA",
            detalle=f"Reserva de {cantidad} x {producto.sku}",
        )

    return Response(
        ReservaSerializer(reserva).data, status=status.HTTP_201_CREATED
    )


@api_view(["GET", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def api_reserva_detalle(request, pk):
    """
    GET: consulta una reserva (su dueño, Administrador u Operador).
    PATCH: cambia la cantidad y ajusta el stock (solo el dueño).
    DELETE: cancela la reserva y DEVUELVE el stock (solo el dueño).
    """
    reserva = get_object_or_404(
        Reserva.objects.select_related("producto", "usuario"), pk=pk
    )
    es_dueno = reserva.usuario_id == request.user.id

    # Quien no es dueño ni gestor ni siquiera debe saber que la reserva existe.
    if not (es_dueno or puede_gestionar_productos(request.user)):
        raise Http404

    if request.method == "GET":
        return Response(ReservaSerializer(reserva).data)

    if not es_dueno:
        return Response(
            {"detail": "Solo el dueño de la reserva puede modificarla o cancelarla."},
            status=status.HTTP_403_FORBIDDEN,
        )

    if request.method == "PATCH":
        serializer = ReservaCantidadSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        nueva_cantidad = serializer.validated_data["cantidad"]

        with transaction.atomic():
            producto = Producto.objects.select_for_update().get(pk=reserva.producto_id)
            # diferencia > 0: pide más unidades; diferencia < 0: devuelve unidades.
            diferencia = nueva_cantidad - reserva.cantidad

            if diferencia > 0 and producto.stock < diferencia:
                return Response(
                    {"detail": "No hay stock suficiente para aumentar la reserva."},
                    status=status.HTTP_409_CONFLICT,
                )

            producto.stock -= diferencia
            producto.save(update_fields=["stock"])

            reserva.cantidad = nueva_cantidad
            reserva.save(update_fields=["cantidad"])

            RegistroAuditoria.objects.create(
                usuario=request.user,
                accion="API_EDITAR_RESERVA",
                detalle=f"Reserva modificada: {producto.sku} -> {nueva_cantidad}",
            )

        return Response(ReservaSerializer(reserva).data)

    # DELETE: cancelar la reserva y devolver las unidades al stock.
    with transaction.atomic():
        producto = Producto.objects.select_for_update().get(pk=reserva.producto_id)
        producto.stock += reserva.cantidad
        producto.save(update_fields=["stock"])

        RegistroAuditoria.objects.create(
            usuario=request.user,
            accion="API_CANCELAR_RESERVA",
            detalle=f"Reserva cancelada: {producto.sku}",
        )
        reserva.delete()

    return Response(status=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------------
# Auditoría (solo lectura, solo Administrador)
# ---------------------------------------------------------------------------

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def api_auditoria(request):
    """GET /api/auditoria/ : últimos 50 registros de auditoría (solo Administrador)."""
    if not es_administrador(request.user):
        return Response(
            {"detail": "Solo un Administrador puede ver la auditoría."},
            status=status.HTTP_403_FORBIDDEN,
        )

    registros = RegistroAuditoria.objects.select_related("usuario")[:50]
    return Response(RegistroAuditoriaSerializer(registros, many=True).data)
