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

from rest_framework.test import APITestCase
from rest_framework import status


class APIProductoTests(APITestCase):
    def setUp(self):
        self.admin_group, _ = Group.objects.get_or_create(name="Administrador")
        self.operador_group, _ = Group.objects.get_or_create(name="Operador")
        self.cliente_group, _ = Group.objects.get_or_create(name="Cliente")

        self.admin = User.objects.create_user(
            username="api_admin",
            password="Password123!",
        )
        self.admin.groups.add(self.admin_group)

        self.operador = User.objects.create_user(
            username="api_operador",
            password="Password123!",
        )
        self.operador.groups.add(self.operador_group)

        self.cliente = User.objects.create_user(
            username="api_cliente",
            password="Password123!",
        )
        self.cliente.groups.add(self.cliente_group)

        self.producto = Producto.objects.create(
            sku="API-001",
            nombre="Producto API",
            descripcion="Producto para probar la API",
            precio="12500.00",
            stock=8,
            sucursal="Talca",
            activo=True,
        )

    def test_get_lista_productos_devuelve_json(self):
        self.client.force_authenticate(user=self.cliente)
        response = self.client.get("/api/productos/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data[0]["sku"], "API-001")

    def test_post_operador_crea_producto(self):
        self.client.force_authenticate(user=self.operador)
        response = self.client.post(
            "/api/productos/",
            {
                "sku": "API-002",
                "nombre": "Producto nuevo",
                "descripcion": "Creado por API",
                "precio": "9900.00",
                "stock": 4,
                "sucursal": "Santiago",
                "activo": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Producto.objects.filter(sku="API-002").exists())

    def test_patch_operador_actualiza_producto(self):
        self.client.force_authenticate(user=self.operador)
        response = self.client.patch(
            f"/api/productos/{self.producto.pk}/",
            {"stock": 15},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 15)

    def test_put_operador_actualiza_producto(self):
        self.client.force_authenticate(user=self.operador)
        response = self.client.put(
            f"/api/productos/{self.producto.pk}/",
            {
                "sku": "API-001",
                "nombre": "Producto reemplazado",
                "descripcion": "Actualizado con PUT",
                "precio": "13000.00",
                "stock": 6,
                "sucursal": "Curicó",
                "activo": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.nombre, "Producto reemplazado")

    def test_delete_admin_elimina_producto(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.delete(
            f"/api/productos/{self.producto.pk}/"
        )

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Producto.objects.filter(pk=self.producto.pk).exists())

    def test_cliente_no_puede_crear_producto(self):
        self.client.force_authenticate(user=self.cliente)
        response = self.client.post(
            "/api/productos/",
            {
                "sku": "API-003",
                "nombre": "No autorizado",
                "precio": "1000.00",
                "stock": 1,
                "sucursal": "Talca",
                "activo": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_api_requiere_autenticacion(self):
        # Sin token JWT la API responde 401 (No autenticado).
        response = self.client.get("/api/productos/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
