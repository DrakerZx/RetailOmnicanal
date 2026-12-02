"""
Pruebas adicionales de la API: JWT, reservas, auditoría, códigos HTTP,
manejo de errores 500 y datos semilla (fixture).

Ejecutar con:  python manage.py test inventario
"""

import os
from io import StringIO
from unittest import mock

from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.db import connection
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Producto, RegistroAuditoria, Reserva

CLAVE = "Password123!"


class BaseAPITest(APITestCase):
    """Crea roles, usuarios y un producto de ejemplo para todas las pruebas."""

    def setUp(self):
        self.g_admin, _ = Group.objects.get_or_create(name="Administrador")
        self.g_oper, _ = Group.objects.get_or_create(name="Operador")
        self.g_cli, _ = Group.objects.get_or_create(name="Cliente")

        self.admin = self._crear_usuario("t_admin", self.g_admin)
        self.operador = self._crear_usuario("t_operador", self.g_oper)
        self.cliente = self._crear_usuario("t_cliente", self.g_cli)
        self.otro = self._crear_usuario("t_otro", self.g_cli)

        self.producto = Producto.objects.create(
            sku="T-001", nombre="Producto prueba", descripcion="x",
            precio="1000.00", stock=10, sucursal="Talca", activo=True,
        )

    def _crear_usuario(self, nombre, grupo):
        usuario = User.objects.create_user(username=nombre, password=CLAVE)
        usuario.groups.add(grupo)
        return usuario

    def _login_jwt(self, nombre):
        """Obtiene un token real vía /api/auth/token/ y lo deja en las cabeceras."""
        r = self.client.post(
            "/api/auth/token/", {"username": nombre, "password": CLAVE}, format="json"
        )
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")


class AutenticacionJWTTests(BaseAPITest):
    def test_login_correcto_entrega_access_y_refresh(self):
        r = self.client.post(
            "/api/auth/token/", {"username": "t_cliente", "password": CLAVE}, format="json"
        )
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertIn("access", r.data)
        self.assertIn("refresh", r.data)

    def test_login_con_clave_incorrecta_devuelve_401(self):
        r = self.client.post(
            "/api/auth/token/", {"username": "t_cliente", "password": "mala"}, format="json"
        )
        self.assertEqual(r.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_endpoint_privado_con_bearer_valido(self):
        self._login_jwt("t_cliente")
        r = self.client.get("/api/productos/")
        self.assertEqual(r.status_code, status.HTTP_200_OK)

    def test_endpoint_privado_con_token_falso_devuelve_401(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer token-inventado")
        r = self.client.get("/api/productos/")
        self.assertEqual(r.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_entrega_nuevo_access(self):
        r = self.client.post(
            "/api/auth/token/", {"username": "t_cliente", "password": CLAVE}, format="json"
        )
        r2 = self.client.post(
            "/api/auth/token/refresh/", {"refresh": r.data["refresh"]}, format="json"
        )
        self.assertEqual(r2.status_code, status.HTTP_200_OK)
        self.assertIn("access", r2.data)

    def test_perfil_informa_rol_y_permisos(self):
        self._login_jwt("t_operador")
        r = self.client.get("/api/auth/perfil/")
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertEqual(r.data["rol"], "Operador")
        self.assertTrue(r.data["puede_gestionar"])
        self.assertFalse(r.data["puede_eliminar"])


class SaludTests(BaseAPITest):
    def test_salud_es_publica_e_informa_motor_de_bd(self):
        r = self.client.get("/api/salud/")
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertEqual(r.data["estado"], "ok")
        self.assertEqual(r.data["base_de_datos"], connection.vendor)


class CodigosHTTPProductosTests(BaseAPITest):
    def test_get_producto_inexistente_devuelve_404(self):
        self.client.force_authenticate(user=self.cliente)
        r = self.client.get("/api/productos/99999/")
        self.assertEqual(r.status_code, status.HTTP_404_NOT_FOUND)

    def test_post_con_precio_negativo_devuelve_400(self):
        self.client.force_authenticate(user=self.admin)
        r = self.client.post(
            "/api/productos/",
            {"sku": "X-1", "nombre": "Malo", "precio": "-5", "stock": 1, "sucursal": "Talca"},
            format="json",
        )
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("precio", r.data)

    def test_post_con_sku_duplicado_devuelve_400(self):
        self.client.force_authenticate(user=self.admin)
        r = self.client.post(
            "/api/productos/",
            {"sku": "T-001", "nombre": "Duplicado", "precio": "10", "stock": 1, "sucursal": "Talca"},
            format="json",
        )
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("sku", r.data)

    def test_operador_no_puede_eliminar_devuelve_403(self):
        self.client.force_authenticate(user=self.operador)
        r = self.client.delete(f"/api/productos/{self.producto.pk}/")
        self.assertEqual(r.status_code, status.HTTP_403_FORBIDDEN)

    def test_eliminar_producto_con_reservas_devuelve_409(self):
        Reserva.objects.create(producto=self.producto, usuario=self.cliente, cantidad=1)
        self.client.force_authenticate(user=self.admin)
        r = self.client.delete(f"/api/productos/{self.producto.pk}/")
        self.assertEqual(r.status_code, status.HTTP_409_CONFLICT)
        self.assertTrue(Producto.objects.filter(pk=self.producto.pk).exists())

    def test_error_inesperado_devuelve_500_en_json(self):
        """Simula una falla interna: la API debe responder JSON 500, no HTML."""
        self.client.force_authenticate(user=self.cliente)
        with mock.patch(
            "inventario.api_views.ProductoSerializer", side_effect=RuntimeError("falla simulada")
        ):
            with self.assertLogs("inventario.exceptions", level="ERROR"):
                r = self.client.get("/api/productos/")
        self.assertEqual(r.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertEqual(r.data["detail"], "Error interno del servidor.")


class ReservasAPITests(BaseAPITest):
    def test_cliente_crea_reserva_y_se_descuenta_stock(self):
        self.client.force_authenticate(user=self.cliente)
        r = self.client.post(
            "/api/reservas/", {"producto": self.producto.pk, "cantidad": 3}, format="json"
        )
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)
        self.assertEqual(r.data["usuario"], "t_cliente")
        self.assertEqual(r.data["producto_sku"], "T-001")  # dato relacionado
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 7)
        self.assertTrue(RegistroAuditoria.objects.filter(accion="API_RESERVA").exists())

    def test_reserva_sin_stock_suficiente_devuelve_409(self):
        self.client.force_authenticate(user=self.cliente)
        self.producto.stock = 2
        self.producto.save()
        r = self.client.post(
            "/api/reservas/", {"producto": self.producto.pk, "cantidad": 5}, format="json"
        )
        self.assertEqual(r.status_code, status.HTTP_409_CONFLICT)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 2)  # no cambió

    def test_reserva_de_producto_inactivo_devuelve_409(self):
        self.producto.activo = False
        self.producto.save()
        self.client.force_authenticate(user=self.cliente)
        r = self.client.post("/api/reservas/", {"producto": self.producto.pk}, format="json")
        self.assertEqual(r.status_code, status.HTTP_409_CONFLICT)

    def test_reserva_con_producto_inexistente_devuelve_400(self):
        self.client.force_authenticate(user=self.cliente)
        r = self.client.post("/api/reservas/", {"producto": 99999, "cantidad": 1}, format="json")
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)

    def test_reserva_con_cantidad_cero_devuelve_400(self):
        self.client.force_authenticate(user=self.cliente)
        r = self.client.post(
            "/api/reservas/", {"producto": self.producto.pk, "cantidad": 0}, format="json"
        )
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)

    def test_patch_cantidad_ajusta_stock(self):
        reserva = Reserva.objects.create(producto=self.producto, usuario=self.cliente, cantidad=2)
        self.producto.stock = 8
        self.producto.save()
        self.client.force_authenticate(user=self.cliente)
        r = self.client.patch(f"/api/reservas/{reserva.pk}/", {"cantidad": 5}, format="json")
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 5)  # pidió 3 unidades más

    def test_delete_cancela_reserva_y_devuelve_stock(self):
        reserva = Reserva.objects.create(producto=self.producto, usuario=self.cliente, cantidad=4)
        self.producto.stock = 6
        self.producto.save()
        self.client.force_authenticate(user=self.cliente)
        r = self.client.delete(f"/api/reservas/{reserva.pk}/")
        self.assertEqual(r.status_code, status.HTTP_204_NO_CONTENT)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 10)
        self.assertFalse(Reserva.objects.filter(pk=reserva.pk).exists())

    def test_cliente_solo_ve_sus_reservas_y_operador_ve_todas(self):
        Reserva.objects.create(producto=self.producto, usuario=self.cliente, cantidad=1)
        Reserva.objects.create(producto=self.producto, usuario=self.otro, cantidad=1)

        self.client.force_authenticate(user=self.cliente)
        self.assertEqual(len(self.client.get("/api/reservas/").data), 1)

        self.client.force_authenticate(user=self.operador)
        self.assertEqual(len(self.client.get("/api/reservas/").data), 2)

    def test_cliente_no_puede_ver_ni_cancelar_reserva_ajena(self):
        ajena = Reserva.objects.create(producto=self.producto, usuario=self.otro, cantidad=1)
        self.client.force_authenticate(user=self.cliente)
        self.assertEqual(
            self.client.get(f"/api/reservas/{ajena.pk}/").status_code, status.HTTP_404_NOT_FOUND
        )
        self.assertEqual(
            self.client.delete(f"/api/reservas/{ajena.pk}/").status_code, status.HTTP_404_NOT_FOUND
        )
        self.assertTrue(Reserva.objects.filter(pk=ajena.pk).exists())

    def test_operador_ve_pero_no_cancela_reserva_ajena(self):
        ajena = Reserva.objects.create(producto=self.producto, usuario=self.otro, cantidad=1)
        self.client.force_authenticate(user=self.operador)
        self.assertEqual(self.client.get(f"/api/reservas/{ajena.pk}/").status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.client.delete(f"/api/reservas/{ajena.pk}/").status_code, status.HTTP_403_FORBIDDEN
        )


class AuditoriaAPITests(BaseAPITest):
    def test_admin_puede_ver_auditoria(self):
        RegistroAuditoria.objects.create(usuario=self.admin, accion="PRUEBA", detalle="d")
        self.client.force_authenticate(user=self.admin)
        r = self.client.get("/api/auditoria/")
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertEqual(r.data[0]["usuario"], "t_admin")

    def test_cliente_no_puede_ver_auditoria(self):
        self.client.force_authenticate(user=self.cliente)
        self.assertEqual(self.client.get("/api/auditoria/").status_code, status.HTTP_403_FORBIDDEN)


class DatosSemillaTests(APITestCase):
    """Verifica que el fixture carga todas las tablas y es consistente."""

    def test_fixture_carga_todas_las_tablas(self):
        call_command("loaddata", "datos_iniciales", verbosity=0)
        self.assertEqual(Group.objects.count(), 3)
        self.assertEqual(User.objects.count(), 4)
        self.assertEqual(Producto.objects.count(), 10)
        self.assertEqual(Reserva.objects.count(), 5)
        self.assertEqual(RegistroAuditoria.objects.count(), 5)

    def test_cargar_semillas_es_idempotente_y_fija_clave_demo(self):
        with mock.patch.dict(os.environ, {"DEMO_PASSWORD": "ClaveDemo.2026"}):
            call_command("cargar_semillas", stdout=StringIO())
            # Se modifica el stock; una segunda ejecución NO debe pisarlo.
            Producto.objects.filter(sku="TEC-001").update(stock=1)
            call_command("cargar_semillas", stdout=StringIO())
        self.assertEqual(Producto.objects.count(), 10)
        self.assertEqual(Producto.objects.get(sku="TEC-001").stock, 1)
        self.assertTrue(User.objects.get(username="cliente_demo").check_password("ClaveDemo.2026"))

    def test_login_jwt_con_usuario_semilla(self):
        with mock.patch.dict(os.environ, {"DEMO_PASSWORD": "ClaveDemo.2026"}):
            call_command("cargar_semillas", stdout=StringIO())
        r = self.client.post(
            "/api/auth/token/",
            {"username": "admin_demo", "password": "ClaveDemo.2026"},
            format="json",
        )
        self.assertEqual(r.status_code, status.HTTP_200_OK)
