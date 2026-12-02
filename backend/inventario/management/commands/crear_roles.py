from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group


class Command(BaseCommand):

    help = "Crea los roles del sistema (Administrador, Operador, Cliente)"

    def handle(self, *args, **kwargs):
        """Crea cada grupo solo si todavía no existe (get_or_create)."""

        roles = [
            "Administrador",
            "Operador",
            "Cliente",
        ]

        for nombre in roles:
            grupo, creado = Group.objects.get_or_create(name=nombre)

            if creado:
                self.stdout.write(
                    self.style.SUCCESS(
                        f"Rol creado: {nombre}"
                    )
                )
            else:
                self.stdout.write(
                    f"El rol ya existe: {nombre}"
                )