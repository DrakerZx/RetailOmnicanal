from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth import login
from django.contrib.auth.models import Group

from .forms import ProductoForm, RegistroForm
from .models import Producto, Reserva, RegistroAuditoria


def es_admin(user):
    """True si el usuario es superusuario o del grupo 'Administrador'."""
    return user.groups.filter(name="Administrador").exists() or user.is_superuser


def es_operador(user):
    """True si el usuario pertenece al grupo 'Operador'."""
    return user.groups.filter(name="Operador").exists()


@login_required
def producto_list(request):
    """Lista todos los productos (vista web con plantilla HTML)."""
    productos = Producto.objects.all()

    return render(
        request,
        "inventario/producto_list.html",
        {"productos": productos},
    )


@login_required
def producto_create(request):
    """Crea un producto. Solo Administrador u Operador; registra auditoría."""

    if not (es_admin(request.user) or es_operador(request.user)):
        raise PermissionDenied

    if request.method == "POST":
        form = ProductoForm(request.POST)

        if form.is_valid():
            producto = form.save()
            RegistroAuditoria.objects.create(
                usuario=request.user,
                accion="CREAR_PRODUCTO",
                detalle=f"Producto creado: {producto.sku}"
            )
            messages.success(
                request,
                f"Producto '{producto.nombre}' creado correctamente."
            )
            return redirect("producto_list")

    else:
        form = ProductoForm()

    return render(
        request,
        "inventario/producto_form.html",
        {
            "form": form,
            "titulo": "Crear producto",
        },
    )


@login_required
def producto_update(request, pk):
    """Edita un producto existente. Solo Administrador u Operador."""

    if not (es_admin(request.user) or es_operador(request.user)):
        raise PermissionDenied

    producto = get_object_or_404(Producto, pk=pk)

    if request.method == "POST":
        form = ProductoForm(request.POST, instance=producto)

        if form.is_valid():
            producto = form.save()

            messages.success(
                request,
                f"Producto '{producto.nombre}' actualizado correctamente."
            )

            return redirect("producto_list")

    else:
        form = ProductoForm(instance=producto)

    return render(
        request,
        "inventario/producto_form.html",
        {
            "form": form,
            "titulo": "Editar producto",
        },
    )


@login_required
def producto_delete(request, pk):
    """Elimina un producto tras confirmar. Solo Administrador."""

    if not es_admin(request.user):
        raise PermissionDenied

    producto = get_object_or_404(Producto, pk=pk)

    if request.method == "POST":
        nombre = producto.nombre
        RegistroAuditoria.objects.create(
            usuario=request.user,
            accion="ELIMINAR_PRODUCTO",
            detalle=f"Producto eliminado: {producto.sku}"
        )
        producto.delete()

        messages.success(
            request,
            f"Producto '{nombre}' eliminado correctamente."
        )

        return redirect("producto_list")

    return render(
        request,
        "inventario/producto_confirm_delete.html",
        {"producto": producto},
    )


@login_required
@transaction.atomic
def producto_reservar(request, pk):
    """Reserva 1 unidad del producto: valida stock, descuenta y audita (transacción atómica)."""

    if request.method != "POST":
        raise PermissionDenied

    producto = get_object_or_404(
        Producto.objects.select_for_update(),
        pk=pk
    )

    if not producto.activo:
        messages.error(
            request,
            "Este producto no está disponible."
        )
        return redirect("producto_list")

    if producto.stock < 1:
        messages.error(
            request,
            "No hay stock disponible."
        )
        return redirect("producto_list")

    producto.stock -= 1
    producto.save(update_fields=["stock"])

    Reserva.objects.create(
        producto=producto,
        usuario=request.user,
        cantidad=1
    )

    RegistroAuditoria.objects.create(
        usuario=request.user,
        accion="RESERVA",
        detalle=f"Reserva del producto {producto.sku}"
    )

    messages.success(
        request,
        f"Reserva realizada correctamente: {producto.nombre}."
    )

    return redirect("producto_list")


@login_required
def mis_reservas(request):
    """Muestra únicamente las reservas del usuario autenticado."""
    reservas = Reserva.objects.filter(
        usuario=request.user
    ).select_related("producto")

    return render(
        request,
        "inventario/mis_reservas.html",
        {"reservas": reservas},
    )


@login_required
@transaction.atomic
def reserva_update(request, pk):
    """Cambia la cantidad de una reserva propia (1 a 10) y ajusta el stock."""
    reserva = get_object_or_404(
        Reserva.objects.select_for_update(),
        pk=pk,
        usuario=request.user
    )

    if request.method != "POST":
        raise PermissionDenied

    cantidad = request.POST.get("cantidad")

    try:
        cantidad = int(cantidad)
    except (TypeError, ValueError):
        messages.error(request, "Cantidad inválida.")
        return redirect("mis_reservas")

    if cantidad < 1 or cantidad > 10:
        messages.error(
            request,
            "La cantidad debe estar entre 1 y 10."
        )
        return redirect("mis_reservas")

    diferencia = cantidad - reserva.cantidad
    producto = Producto.objects.select_for_update().get(
        pk=reserva.producto.pk
    )

    if diferencia > 0 and producto.stock < diferencia:
        messages.error(
            request,
            "No hay suficiente stock disponible."
        )
        return redirect("mis_reservas")

    producto.stock -= diferencia
    producto.save(update_fields=["stock"])

    reserva.cantidad = cantidad
    reserva.save(update_fields=["cantidad"])

    RegistroAuditoria.objects.create(
        usuario=request.user,
        accion="EDITAR_RESERVA",
        detalle=f"Reserva modificada: {producto.sku}"
    )

    messages.success(
        request,
        "Reserva actualizada correctamente."
    )

    return redirect("mis_reservas")


@login_required
@transaction.atomic
def reserva_delete(request, pk):
    """Cancela una reserva propia y devuelve las unidades al stock."""
    reserva = get_object_or_404(
        Reserva.objects.select_for_update(),
        pk=pk,
        usuario=request.user
    )

    if request.method != "POST":
        raise PermissionDenied

    producto = Producto.objects.select_for_update().get(
        pk=reserva.producto.pk
    )

    producto.stock += reserva.cantidad
    producto.save(update_fields=["stock"])

    RegistroAuditoria.objects.create(
        usuario=request.user,
        accion="CANCELAR_RESERVA",
        detalle=f"Reserva cancelada: {producto.sku}"
    )

    reserva.delete()

    messages.success(
        request,
        "Reserva cancelada correctamente."
    )

    return redirect("mis_reservas")


def registro(request):
    """Autoregistro de clientes: crea el usuario y lo asigna al grupo 'Cliente'."""
    if request.user.is_authenticated:
        return redirect("producto_list")

    if request.method == "POST":
        form = RegistroForm(request.POST)

        if form.is_valid():
            usuario = form.save()

            cliente = Group.objects.get(name="Cliente")
            usuario.groups.add(cliente)

            login(request, usuario)

            messages.success(
                request,
                "Cuenta creada correctamente."
            )

            return redirect("producto_list")
    else:
        form = RegistroForm()

    return render(
        request,
        "registration/registro.html",
        {"form": form},
    )