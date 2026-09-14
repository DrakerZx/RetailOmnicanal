from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

from .models import Producto, Reserva


class SeguridadYFuncionalidadTests(TestCase):

    def setUp(self):
        # Crear roles
        self.admin_group = Group.objects.create(name="Administrador")
        self.operador_group = Group.objects.create(name="Operador")
        self.cliente_group = Group.objects.create(name="Cliente")

        # Crear usuarios
        self.admin = User.objects.create_user(
            username="admin_test",
            password="Password123!"
        )
        self.admin.groups.add(self.admin_group)

        self.operador = User.objects.create_user(
            username="operador_test",
            password="Password123!"
        )
        self.operador.groups.add(self.operador_group)

        self.cliente = User.objects.create_user(
            username="cliente_test",
            password="Password123!"
        )
        self.cliente.groups.add(self.cliente_group)

        self.otro_cliente = User.objects.create_user(
            username="otro_cliente_test",
            password="Password123!"
        )
        self.otro_cliente.groups.add(self.cliente_group)

        # Crear producto de prueba
        self.producto = Producto.objects.create(
            sku="TEST-001",
            nombre="Producto de prueba",
            descripcion="Producto utilizado para pruebas.",
            precio=10000,
            stock=10,
            sucursal="Santiago",
            activo=True
        )

    def test_usuario_no_autenticado_debe_ir_al_login(self):
        response = self.client.get(reverse("producto_list"))

        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response.url)

    def test_admin_puede_crear_producto(self):
        self.client.login(
            username="admin_test",
            password="Password123!"
        )

        response = self.client.post(
            reverse("producto_create"),
            {
                "sku": "TEST-002",
                "nombre": "Nuevo producto",
                "descripcion": "Producto nuevo",
                "precio": "5000",
                "stock": "20",
                "sucursal": "Talca",
                "activo": True,
            }
        )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Producto.objects.filter(sku="TEST-002").exists()
        )

    def test_cliente_no_puede_crear_producto(self):
        self.client.login(
            username="cliente_test",
            password="Password123!"
        )

        response = self.client.get(
            reverse("producto_create")
        )

        self.assertEqual(response.status_code, 403)

    def test_operador_no_puede_eliminar_producto(self):
        self.client.login(
            username="operador_test",
            password="Password123!"
        )

        response = self.client.get(
            reverse(
                "producto_delete",
                kwargs={"pk": self.producto.pk}
            )
        )

        self.assertEqual(response.status_code, 403)

    def test_reserva_descuenta_stock(self):
        self.client.login(
            username="cliente_test",
            password="Password123!"
        )

        stock_inicial = self.producto.stock

        response = self.client.post(
            reverse(
                "producto_reservar",
                kwargs={"pk": self.producto.pk}
            )
        )

        self.assertEqual(response.status_code, 302)

        self.producto.refresh_from_db()

        self.assertEqual(
            self.producto.stock,
            stock_inicial - 1
        )

        self.assertTrue(
            Reserva.objects.filter(
                usuario=self.cliente,
                producto=self.producto
            ).exists()
        )

    def test_cliente_solo_ve_sus_reservas(self):
        reserva_propia = Reserva.objects.create(
            producto=self.producto,
            usuario=self.cliente,
            cantidad=1
        )

        Reserva.objects.create(
            producto=self.producto,
            usuario=self.otro_cliente,
            cantidad=1
        )

        self.client.login(
            username="cliente_test",
            password="Password123!"
        )

        response = self.client.get(
            reverse("mis_reservas")
        )

        self.assertEqual(response.status_code, 200)

        reservas = response.context["reservas"]

        self.assertEqual(reservas.count(), 1)
        self.assertEqual(reservas.first().pk, reserva_propia.pk)

    def test_cliente_no_puede_modificar_reserva_ajena(self):
        reserva = Reserva.objects.create(
            producto=self.producto,
            usuario=self.otro_cliente,
            cantidad=1
        )

        self.client.login(
            username="cliente_test",
            password="Password123!"
        )

        response = self.client.post(
            reverse(
                "reserva_update",
                kwargs={"pk": reserva.pk}
            ),
            {
                "cantidad": 5
            }
        )

        self.assertEqual(response.status_code, 404)

        reserva.refresh_from_db()

        self.assertEqual(reserva.cantidad, 1)

    def test_cancelar_reserva_devuelve_stock(self):
        self.client.login(
            username="cliente_test",
            password="Password123!"
        )

        reserva = Reserva.objects.create(
            producto=self.producto,
            usuario=self.cliente,
            cantidad=2
        )

        self.producto.stock -= 2
        self.producto.save(update_fields=["stock"])

        stock_antes = self.producto.stock

        response = self.client.post(
            reverse(
                "reserva_delete",
                kwargs={"pk": reserva.pk}
            )
        )

        self.assertEqual(response.status_code, 302)

        self.producto.refresh_from_db()

        self.assertEqual(
            self.producto.stock,
            stock_antes + 2
        )

        self.assertFalse(
            Reserva.objects.filter(pk=reserva.pk).exists()
        )