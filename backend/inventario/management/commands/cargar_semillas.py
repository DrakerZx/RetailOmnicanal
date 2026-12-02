import os

from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import BaseCommand

from inventario.models import Producto

# Usuarios incluidos en el fixture datos_iniciales.json
USUARIOS_DEMO = ["admin_demo", "operador_demo", "cliente_demo", "cliente_demo2"]


class Command(BaseCommand):
    help = (
        "Carga los datos semilla (fixture datos_iniciales.json) solo si la base "
        "de datos está vacía, y asigna la clave de los usuarios demo desde la "
        "variable de entorno DEMO_PASSWORD."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--forzar",
            action="store_true",
            help="Recarga el fixture aunque ya existan productos (reinicia sus valores).",
        )

    def handle(self, *args, **opciones):
        """Carga el fixture una sola vez y luego fija la contraseña de los usuarios demo."""
        if Producto.objects.exists() and not opciones["forzar"]:
            # Evita pisar el stock real cada vez que Render reinicia el contenedor.
            self.stdout.write("La base de datos ya tiene productos: no se cargan semillas.")
        else:
            call_command("loaddata", "datos_iniciales")
            self.stdout.write(self.style.SUCCESS("Datos semilla cargados."))

        self._fijar_clave_usuarios_demo()

    def _fijar_clave_usuarios_demo(self):
        """
        El fixture trae los usuarios sin contraseña utilizable (no se guardan
        claves en el repositorio). Aquí se les asigna la de DEMO_PASSWORD.
        """
        clave = os.environ.get("DEMO_PASSWORD")
        if not clave:
            self.stdout.write(
                self.style.WARNING(
                    "DEMO_PASSWORD no está definida: los usuarios demo no podrán iniciar sesión."
                )
            )
            return

        for usuario in User.objects.filter(username__in=USUARIOS_DEMO):
            usuario.set_password(clave)  # set_password guarda el hash, no el texto plano
            usuario.save(update_fields=["password"])
        self.stdout.write(self.style.SUCCESS("Contraseña de usuarios demo actualizada."))
