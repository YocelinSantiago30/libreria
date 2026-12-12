from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

GRUPOS = {
    "Catálogo": ["add_libro", "change_libro", "view_libro"],
    "Moderación": ["moderar_resenas"],
    "Gerencia": ["delete_libro"],
}


class Command(BaseCommand):
    help = "Crea los grupos de la Librería con sus permisos."

    def handle(self, *args, **options):
        for nombre, codenames in GRUPOS.items():
            grupo, creado = Group.objects.get_or_create(name=nombre)
            permisos = Permission.objects.filter(
                content_type__app_label="libros", codename__in=codenames
            )
            grupo.permissions.set(permisos)
            estado = "creado" if creado else "ya existía"
            self.stdout.write(
                self.style.SUCCESS(f"Grupo {nombre} {estado}: {permisos.count()} permisos")
            )
